import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import models, transforms
from PIL import Image, ImageChops, ImageEnhance
import io
import numpy as np
import os
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV

# -------------------------------------------------------------------
# 1. Preprocessing Logic: Error Level Analysis (ELA)
# -------------------------------------------------------------------

def generate_ela(image_path, quality=90):
    """
    Generates an Error Level Analysis (ELA) image.
    
    Args:
        image_path (str): Path to the source image.
        quality (int): JPEG quality for resaving (default=90).
        
    Returns:
        PIL.Image.Image: The processed ELA image.
    """
    # Open original image
    original = Image.open(image_path).convert('RGB')
    
    # Save to buffer with specific quality and NO subsampling to avoid extra noise
    buffer = io.BytesIO()
    original.save(buffer, 'JPEG', quality=quality, subsampling=0)
    buffer.seek(0)
    
    # Open the compressed image from buffer
    resaved = Image.open(buffer)
    
    # Compute absolute difference
    ela_image = ImageChops.difference(original, resaved)
    
    # Scale the difference to maximize visibility (approx 0-255 range)
    # We find the max difference and scale accordingly, or just multiply by a factor.
    # Common ELA practice: multiply by a scale factor (e.g., 10 or 20) or normalize.
    # The requirement says: "Scales the difference to maximize visibility (0-255)."
    # We will use ImageEnhance.Brightness to scale pixel values.
    
    extrema = ela_image.getextrema()
    max_diff = max([ex[1] for ex in extrema])
    
    if max_diff == 0:
        max_diff = 1 # avoid division by zero
        
    scale = 255.0 / max_diff
    ela_image = ImageEnhance.Brightness(ela_image).enhance(scale)
    
    return ela_image

# -------------------------------------------------------------------
# 2. Architecture Specification: Dual-Stream Neural Network
# -------------------------------------------------------------------

class DualStreamForensicNet(nn.Module):
    def __init__(self):
        super(DualStreamForensicNet, self).__init__()
        
        # --- Stream A: RGB Stream (EfficientNet-B0) ---
        # Load pretrained weights
        weights = models.EfficientNet_B0_Weights.DEFAULT
        self.stream_a = models.efficientnet_b0(weights=weights)
        
        # Freeze first 70% of layers
        # EfficientNet features are in .features
        total_layers = len(list(self.stream_a.features.children()))
        freeze_idx = int(0.7 * total_layers)
        
        for idx, child in enumerate(self.stream_a.features.children()):
            if idx < freeze_idx:
                for param in child.parameters():
                    param.requires_grad = False
        
        # Replace classifier to output a feature vector instead of class scores
        # EfficientNet-B0 default classifier has a Dropout and a Linear layer.
        # We want the features before the final classification.
        # The classifier input features size is 1280 for B0.
        self.stream_a.classifier = nn.Identity() # Pass through raw features (usually pooled)
        # Note: efficientnet forward returns output of classifier. 
        # By setting classifier to Identity, we get the pooled features (1280 dim).
        
        
        # --- Stream B: ELA Stream (Custom Shallow CNN) ---
        self.stream_b = nn.Sequential(
            # Layer 1
            nn.Conv2d(in_channels=3, out_channels=32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2), # 224 -> 112
            
            # Layer 2
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2), # 112 -> 56
            
            # Layer 3
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(2), # 56 -> 28
            
            # Global Average Pooling to get a feature vector
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten() 
            # Output dim will be 128
        )
        
        # --- Fusion Layer ---
        # Stream A features (rgb): 1280
        # Stream B features (ela): 128
        # Total concatenated: 1408
        self.fusion_dim = 1280 + 128
        
        self.fusion_head = nn.Sequential(
            nn.Linear(self.fusion_dim, 1024),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(1024, 512),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(512, 1),
            nn.Sigmoid()
        )
        
    def extract_features(self, rgb_input, ela_input):
        """
        Extracts concatenated feature vector (Stream A + Stream B) without classification.
        Returns: Tensor of shape (B, 1408)
        """
        # Stream A
        # EfficientNet forward passes through features -> avgpool -> classifier(Identity)
        feat_a = self.stream_a(rgb_input) 
        
        # Stream B
        feat_b = self.stream_b(ela_input)
        
        # Concatenate
        combined = torch.cat((feat_a, feat_b), dim=1)
        return combined

    def classify_features(self, features):
        """
        Passes pre-computed features through the fusion head.
        """
        return self.fusion_head(features)

    def forward(self, rgb_input, ela_input):
        """
        Args:
            rgb_input: Tensor of shape (B, 3, 224, 224)
            ela_input: Tensor of shape (B, 3, 224, 224)
        """
        combined = self.extract_features(rgb_input, ela_input)
        
        # Fusion
        output = self.classify_features(combined)
        return output

# -------------------------------------------------------------------
# 3. Scoring Engine (Ensemble & Calibration)
# -------------------------------------------------------------------

class AuthenticityScorer:
    def __init__(self, model_path=None):
        self.model = DualStreamForensicNet()
        if model_path and os.path.exists(model_path):
            self.model.load_state_dict(torch.load(model_path))
        self.model.eval()
        
        # Optimizer for Online Feedback Learning (Only updates Fusion Head)
        # Increased LR to 0.05 + Momentum to drastically shift weights on feedback
        self.optimizer = optim.SGD(self.model.fusion_head.parameters(), lr=0.05, momentum=0.9)
        self.criterion = nn.BCELoss()
        
        # Face Specialist placeholder (dummy predictor)
        self.face_specialist = lambda x: 0.5 # Dummy neutral score
        
        # Calibration (Platt Scaling)
        self.calibrator = LogisticRegression()
        self.calibrator.fit(np.array([[-5], [0], [5]]), np.array([0, 0, 1]))

    def train_on_feedback(self, features, is_real):
        """
        Performs robust training on the Fusion Head using cached features.
        
        POISON CONTROL / SKEPTICISM LOGIC:
        1. Calculates current Model Confidence.
        2. Scales Learning Rate based on confidence.
           - If Model is unsure (0.5), LR is high (0.1).
           - If Model is confident (0.9), LR is low (0.01).
           This prevents a single malicious user from overturning a strong conviction.
        3. Uses Label Smoothing (0.9 / 0.1) instead of Hard Targets to prevent overfitting.
        
        Args:
            features: Tensor of shape (1, 1408)
            is_real: Boolean
        """
        self.model.eval()
        with torch.no_grad():
            current_prob = self.model.classify_features(features).item()
            
        # Calculate Confidence (0.0 to 0.5 distance from center)
        dist = abs(current_prob - 0.5)
        # Scaler: If dist is 0 (unsure), factor is 1.0. If dist is 0.5 (sure), factor is 0.0 + epsilon
        # We add a base trust factor so it never hits 0.
        trust_factor = 1.0 - (dist * 1.8) # 0.5 -> 0.1, 0.0 -> 1.0
        trust_factor = max(0.1, trust_factor)
        
        # Dynamic Learning Rate
        base_lr = 0.1
        effective_lr = base_lr * trust_factor
        
        # Re-initialize optimizer with dynamic LR for this step
        optimizer = optim.SGD(self.model.fusion_head.parameters(), lr=effective_lr, momentum=0.9)
        criterion = nn.BCELoss()
        
        self.model.train()
        
        # Label Smoothing (Soft Targets) for Robustness
        # Instead of 1.0/0.0, use 0.9/0.1
        target_val = 0.9 if is_real else 0.1
        target = torch.tensor([[target_val]])
        
        final_loss = 0.0
        # Reduced loops to 3 to balance responsiveness vs robustness
        for _ in range(3):
            optimizer.zero_grad()
            output = self.model.classify_features(features)
            loss = criterion(output, target)
            loss.backward()
            optimizer.step()
            final_loss = loss.item()
        
        self.model.eval()
        return final_loss

    def get_score(self, rgb_tensor, ela_tensor):
        """
        Returns raw model probability as score (0-100).
        Directly reflects model weights for maximum responsiveness to feedback.
        """
        self.model.eval()
        with torch.no_grad():
            prob = self.model(rgb_tensor, ela_tensor).item()
        return prob * 100


# -------------------------------------------------------------------
# 4. Dummy Training Loop
# -------------------------------------------------------------------

if __name__ == "__main__":
    print("Initializing Dual-Stream Forensic MVP...")
    
    # Instantiate Model
    model = DualStreamForensicNet()
    # print(model) # Optional: verify structure
    
    # Loss and Optimizer
    criterion = nn.BCELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    
    # create dummy data
    batch_size = 4
    input_shape = (batch_size, 3, 224, 224)
    
    # Random Tensors pretending to be loaded images and their ELAs
    rgb_batch = torch.randn(input_shape)
    ela_batch = torch.randn(input_shape)
    labels = torch.tensor([[0], [1], [0], [1]], dtype=torch.float32) # 0=Fake, 1=Real (example)
    
    print("\nStarting dummy training loop...")
    model.train()
    for epoch in range(2):
        optimizer.zero_grad()
        
        # Forward pass
        outputs = model(rgb_batch, ela_batch)
        
        # Loss calculation
        loss = criterion(outputs, labels)
        
        # Backward pass
        loss.backward()
        optimizer.step()
        
        print(f"Epoch [{epoch+1}/2], Loss: {loss.item():.4f}")
        
    print("\nTraining loop complete.")
    
    # Verify ELA function (Requires an actual image to test, creating a dummy one)
    print("\nVerifying ELA generation...")
    try:
        dummy_img = Image.new('RGB', (224, 224), color = 'red')
        dummy_path = "temp_dummy.jpg"
        dummy_img.save(dummy_path)
        
        ela_result = generate_ela(dummy_path)
        print(f"ELA Generated. Size: {ela_result.size}, Mode: {ela_result.mode}")
        
        # Clean up
        import os
        os.remove(dummy_path)
    except Exception as e:
        print(f"ELA Verification Failed: {e}")

    print("\nSystem ready.")
