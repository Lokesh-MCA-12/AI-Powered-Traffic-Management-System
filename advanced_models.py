import numpy as np
import time
import os
import random
from PIL import Image, ImageDraw, ImageFont

# Try importing deep learning libraries; use simulation if unavailable
try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    # Mock PyTorch objects for type checks or baseline syntax
    class nn_Module: pass
    nn = nn_Module()
    F = None

try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except ImportError:
    ULTRALYTICS_AVAILABLE = False
    YOLO = None

# =====================================================================
# 1. Spatio-Temporal Graph Neural Network (STGCN) PyTorch Implementation
# =====================================================================

if TORCH_AVAILABLE:
    class GraphConvolution(torch.nn.Module):
        """Standard Graph Convolutional Network (GCN) layer"""
        def __init__(self, in_features, out_features):
            super(GraphConvolution, self).__init__()
            self.in_features = in_features
            self.out_features = out_features
            self.weight = torch.nn.Parameter(torch.FloatTensor(in_features, out_features))
            self.bias = torch.nn.Parameter(torch.FloatTensor(out_features))
            self.reset_parameters()

        def reset_parameters(self):
            stdv = 1. / np.sqrt(self.weight.size(1))
            self.weight.data.uniform_(-stdv, stdv)
            self.bias.data.uniform_(-stdv, stdv)

        def forward(self, x, adj):
            # x shape: [batch_size, num_nodes, in_features]
            # adj shape: [num_nodes, num_nodes]
            support = torch.matmul(x, self.weight)
            # Batch matrix multiplication
            output = torch.matmul(adj, support)
            return output + self.bias

    class TemporalConv(torch.nn.Module):
        """Temporal 1D Convolutional block for time-series modeling"""
        def __init__(self, in_channels, out_channels, kernel_size=3):
            super(TemporalConv, self).__init__()
            self.conv = torch.nn.Conv1d(
                in_channels=in_channels,
                out_channels=out_channels,
                kernel_size=kernel_size,
                padding=(kernel_size - 1) // 2
            )
            self.relu = torch.nn.ReLU()

        def forward(self, x):
            # x shape: [batch_size, num_nodes, time_steps, features]
            # Reshape for Conv1D: [batch_size * num_nodes, features, time_steps]
            batch_size, num_nodes, time_steps, features = x.shape
            x = x.permute(0, 1, 3, 2).reshape(batch_size * num_nodes, features, time_steps)
            x = self.conv(x)
            x = self.relu(x)
            # Reshape back: [batch_size, num_nodes, time_steps, out_channels]
            out_features = x.shape[1]
            x = x.reshape(batch_size, num_nodes, out_features, time_steps).permute(0, 1, 3, 2)
            return x

    class SpatioTemporalGCNBlock(torch.nn.Module):
        """STGCN block integrating spatial and temporal modeling layers"""
        def __init__(self, in_features, hidden_features, out_features):
            super(SpatioTemporalGCNBlock, self).__init__()
            self.temporal_1 = TemporalConv(in_features, hidden_features)
            self.spatial = GraphConvolution(hidden_features, hidden_features)
            self.temporal_2 = TemporalConv(hidden_features, out_features)
            self.ln = torch.nn.LayerNorm(out_features)

        def forward(self, x, adj):
            # Input x shape: [batch_size, num_nodes, time_steps, in_features]
            x = self.temporal_1(x)
            
            # Apply Spatial GCN to each time step
            batch_size, num_nodes, time_steps, hidden_f = x.shape
            spatial_outs = []
            for t in range(time_steps):
                step_x = x[:, :, t, :] # [batch_size, num_nodes, hidden_f]
                spatial_out = self.spatial(step_x, adj) # [batch_size, num_nodes, hidden_f]
                spatial_outs.append(spatial_out.unsqueeze(2))
            
            x = torch.cat(spatial_outs, dim=2)
            x = self.temporal_2(x)
            return self.ln(x)

    class SpatioTemporalGCN(torch.nn.Module):
        """Top-level Spatio-Temporal GNN for network-wide traffic forecasting"""
        def __init__(self, num_nodes, in_features=1, out_features=1, time_steps_in=6, time_steps_out=1):
            super(SpatioTemporalGCN, self).__init__()
            self.st_block1 = SpatioTemporalGCNBlock(in_features, 16, 32)
            self.st_block2 = SpatioTemporalGCNBlock(32, 32, 16)
            self.fully_connected = torch.nn.Linear(time_steps_in * 16, time_steps_out)

        def forward(self, x, adj):
            # x shape: [batch_size, num_nodes, time_steps_in, in_features]
            # adj shape: [num_nodes, num_nodes]
            x = self.st_block1(x, adj)
            x = self.st_block2(x, adj)
            
            # Flatten the temporal dimension for predicting the target time steps
            batch_size, num_nodes, time_steps, features = x.shape
            x = x.reshape(batch_size, num_nodes, time_steps * features)
            output = self.fully_connected(x) # [batch_size, num_nodes, time_steps_out]
            return output
else:
    # Define a dummy class if torch is unavailable
    class SpatioTemporalGCN:
        def __init__(self, *args, **kwargs):
            pass

# =====================================================================
# 2. YOLOv8 Edge Vision Module
# =====================================================================

class YOLOVehicleDetector:
    """Wrapper class for YOLO-based vehicle tracking and queue-length estimation"""
    def __init__(self, model_weight_path="yolov8n.pt"):
        self.model_path = model_weight_path
        self.model = None
        self.classes_of_interest = {2: 'car', 3: 'motorcycle', 5: 'bus', 7: 'truck'}
        
        if ULTRALYTICS_AVAILABLE:
            try:
                # Instantiate YOLO model (will download weights if not present)
                self.model = YOLO(model_weight_path)
            except Exception:
                self.model = None

    def analyze_frame(self, image_path):
        """
        Analyze a static traffic camera frame and returns vehicle detection list
        
        Returns:
            dict: Detection results containing class counts, queue length, and bounding boxes
        """
        if not ULTRALYTICS_AVAILABLE or self.model is None:
            return self.get_simulated_detections()
            
        try:
            results = self.model(image_path)[0]
            boxes = results.boxes
            
            vehicle_counts = {'car': 0, 'motorcycle': 0, 'bus': 0, 'truck': 0}
            detections = []
            
            for box in boxes:
                class_id = int(box.cls[0].item())
                confidence = float(box.conf[0].item())
                
                if class_id in self.classes_of_interest:
                    class_name = self.classes_of_interest[class_id]
                    vehicle_counts[class_name] += 1
                    
                    xyxy = box.xyxy[0].tolist() # [xmin, ymin, xmax, ymax]
                    detections.append({
                        'class': class_name,
                        'confidence': confidence,
                        'bbox': xyxy
                    })
                    
            # Estimate queue length (in meters) based on the spread of bounding boxes along the y-axis
            # Higher y coordinates are closer to the camera. We compute the vertical spread.
            if detections:
                ymin_coords = [det['bbox'][1] for det in detections]
                ymax_coords = [det['bbox'][3] for det in detections]
                vertical_span = max(ymax_coords) - min(ymin_coords)
                # Map pixel span to estimated meters (rough proxy: 0.15 meters per pixel)
                queue_length_meters = round(vertical_span * 0.15, 1)
            else:
                queue_length_meters = 0.0
                
            return {
                'detected_vehicles': detections,
                'vehicle_counts': vehicle_counts,
                'total_count': len(detections),
                'queue_length_meters': queue_length_meters,
                'status': 'success'
            }
        except Exception:
            return self.get_simulated_detections()

    def get_simulated_detections(self, seed_num=None):
        """Generate simulated detection metrics when physical feeds or packages are missing"""
        if seed_num is not None:
            random.seed(seed_num)
            
        car_count = random.randint(4, 18)
        moto_count = random.randint(2, 8)
        bus_count = random.randint(0, 2)
        truck_count = random.randint(0, 3)
        
        total = car_count + moto_count + bus_count + truck_count
        # Simulated queue length
        queue = round(total * 2.8 + random.uniform(-3, 3), 1)
        queue = max(0.0, queue)
        
        return {
            'detected_vehicles': [
                {'class': 'car', 'confidence': round(random.uniform(0.75, 0.98), 2), 'bbox': [0,0,0,0]}
                for _ in range(total)
            ],
            'vehicle_counts': {
                'car': car_count,
                'motorcycle': moto_count,
                'bus': bus_count,
                'truck': truck_count
            },
            'total_count': total,
            'queue_length_meters': queue,
            'status': 'simulated'
        }

# =====================================================================
# 3. Global Graph Inference Hook
# =====================================================================

def get_gnn_traffic_predictions(nodes, connections, historical_speeds=None):
    """
    Run STGCN model inference to predict traffic conditions on road network nodes.
    
    Args:
        nodes (list): List of node identifiers (e.g. H3 hexagon addresses)
        connections (list): List of tuples representing edges (u, v) between nodes
        historical_speeds (dict): Node-to-speed time series dictionary
        
    Returns:
        dict: Node ID mapped to predicted congestion rating (0.0 to 1.0)
    """
    num_nodes = len(nodes)
    if num_nodes == 0:
        return {}

    # If PyTorch is available, run a forward pass with initialized/random weights
    if TORCH_AVAILABLE:
        try:
            # Create mapping for nodes to matrix indices
            node_to_idx = {node: i for i, node in enumerate(nodes)}
            
            # Construct adjacency matrix A
            adj = torch.eye(num_nodes)
            for u, v in connections:
                if u in node_to_idx and v in node_to_idx:
                    idx_u = node_to_idx[u]
                    idx_v = node_to_idx[v]
                    adj[idx_u, idx_v] = 1.0
                    adj[idx_v, idx_u] = 1.0 # Symmetric/undirected graph
            
            # Normalize adjacency matrix D^(-1/2) A D^(-1/2)
            deg = torch.sum(adj, dim=1)
            deg_inv_sqrt = torch.pow(deg, -0.5)
            deg_inv_sqrt[torch.isinf(deg_inv_sqrt)] = 0.0
            d_mat = torch.diag(deg_inv_sqrt)
            normalized_adj = torch.matmul(torch.matmul(d_mat, adj), d_mat)
            
            # Instantiate model
            model = SpatioTemporalGCN(num_nodes=num_nodes, in_features=1, time_steps_in=6, time_steps_out=1)
            model.eval()
            
            # Formulate input tensor [batch_size=1, num_nodes, time_steps=6, features=1]
            x_input = torch.zeros(1, num_nodes, 6, 1)
            
            # Fill with historical speeds if available
            for node, idx in node_to_idx.items():
                if historical_speeds and node in historical_speeds:
                    speeds = historical_speeds[node]
                    # Ensure 6 steps
                    speeds = (speeds + [45.0]*6)[:6]
                    for t, s in enumerate(speeds):
                        # Normalize speed (e.g. proxy metric)
                        x_input[0, idx, t, 0] = float(s) / 100.0
                else:
                    # Random baseline speed
                    base = 0.4 + 0.3 * np.sin(idx * 0.5)
                    for t in range(6):
                        x_input[0, idx, t, 0] = base + random.uniform(-0.05, 0.05)
            
            with torch.no_grad():
                output = model(x_input, normalized_adj) # Shape: [1, num_nodes, 1]
                
            predictions = {}
            for node, idx in node_to_idx.items():
                pred_val = float(output[0, idx, 0].item())
                # Clip value between 0.0 and 1.0
                predictions[node] = float(np.clip(pred_val, 0.0, 1.0))
                
            return predictions
        except Exception:
            pass # Fall through to simulated predictions on error

    # Simulated GNN implementation:
    # Congestion propagates through adjacent connected nodes.
    # We assign baseline congestions and smooth them along connections.
    predictions = {}
    
    # Base random values
    for node in nodes:
        # Seeded value based on string hash to make it semi-deterministic for same node
        node_seed = sum(ord(c) for c in str(node))
        np.random.seed(node_seed)
        predictions[node] = np.random.uniform(0.1, 0.7)
        
    # Smooth congestion along connections to simulate GCN spatial messaging
    for _ in range(2): # 2 layers of GCN spatial smoothing
        temp_preds = predictions.copy()
        for u, v in connections:
            if u in predictions and v in predictions:
                avg = (predictions[u] + predictions[v]) / 2.0
                # Move slightly towards average (simulates message passing)
                temp_preds[u] = temp_preds[u] * 0.7 + avg * 0.3
                temp_preds[v] = temp_preds[v] * 0.7 + avg * 0.3
        predictions = temp_preds
        
    # Add random temporal noise
    for node in nodes:
        predictions[node] = float(np.clip(predictions[node] + random.uniform(-0.05, 0.05), 0.0, 1.0))
        
    return predictions

# =====================================================================
# 4. PIL Real-Time Traffic Junction Visualizer
# =====================================================================

def get_simulated_camera_feed(detection_data):
    """
    Generate an annotated PIL Image representing a smart traffic camera feed 
    with YOLOv8 bounding boxes and telemetry.
    
    Args:
        detection_data (dict): Dict returned from YOLOVehicleDetector
        
    Returns:
        PIL.Image: Annotated traffic camera feed image
    """
    # Create image canvas (640x480) with asphalt-gray background
    width, height = 640, 480
    image = Image.new("RGB", (width, height), "#2D2E30")
    draw = ImageDraw.Draw(image)
    
    # 1. Draw Junction Road Layout (Intersection)
    # Draw vertical road
    draw.rectangle([220, 0, 420, height], fill="#1F2022")
    # Draw horizontal road
    draw.rectangle([0, 140, width, 340], fill="#1F2022")
    
    # Lane divider lines (dashed)
    def draw_dashed_line(xy, fill, width=2, dash_len=15, gap_len=10):
        x1, y1, x2, y2 = xy
        if x1 == x2: # Vertical
            curr_y = y1
            while curr_y < y2:
                draw.line([x1, curr_y, x1, min(curr_y + dash_len, y2)], fill=fill, width=width)
                curr_y += dash_len + gap_len
        elif y1 == y2: # Horizontal
            curr_x = x1
            while curr_x < x2:
                draw.line([curr_x, y1, min(curr_x + dash_len, x2), y1], fill=fill, width=width)
                curr_x += dash_len + gap_len
                
    # Center lines
    draw_dashed_line([320, 0, 320, height], fill="#FFCC00", width=3)
    draw_dashed_line([0, 240, width, 240], fill="#FFCC00", width=3)
    
    # Outer lanes (white lines)
    draw.line([220, 0, 220, 140], fill="#FFFFFF", width=3)
    draw.line([220, 340, 220, height], fill="#FFFFFF", width=3)
    draw.line([420, 0, 420, 140], fill="#FFFFFF", width=3)
    draw.line([420, 340, 420, height], fill="#FFFFFF", width=3)
    
    draw.line([0, 140, 220, 140], fill="#FFFFFF", width=3)
    draw.line([420, 140, width, 140], fill="#FFFFFF", width=3)
    draw.line([0, 340, 220, 340], fill="#FFFFFF", width=3)
    draw.line([420, 340, width, 340], fill="#FFFFFF", width=3)
    
    # Draw zebra crossings (white rectangles)
    for offset in range(230, 410, 20):
        draw.rectangle([offset, 120, offset+10, 135], fill="#EAEAEA")
        draw.rectangle([offset, 345, offset+10, 360], fill="#EAEAEA")
        
    for offset in range(150, 330, 20):
        draw.rectangle([200, offset, 215, offset+10], fill="#EAEAEA")
        draw.rectangle([425, offset, 440, offset+10], fill="#EAEAEA")

    # 2. Draw Vehicles with YOLO Bounding Boxes
    # If the bounding boxes are simulated (i.e. [0,0,0,0]), we generate realistic coordinates.
    # Otherwise, we use the provided boxes.
    counts = detection_data['vehicle_counts']
    
    # We will spawn vehicles in lanes.
    # North-bound lane (center_x = 370)
    # South-bound lane (center_x = 270)
    # East-bound lane (center_y = 290)
    # West-bound lane (center_y = 190)
    
    lanes = [
        {'dir': 'vertical_south', 'center_x': 270, 'y_range': [20, 110]},
        {'dir': 'vertical_north', 'center_x': 370, 'y_range': [370, 460]},
        {'dir': 'horizontal_east', 'center_y': 290, 'x_range': [20, 190]},
        {'dir': 'horizontal_west', 'center_y': 190, 'x_range': [450, 620]}
    ]
    
    # Setup vehicle presets
    # Color, width, length
    vehicle_presets = {
        'car': {'color': '#3A86C8', 'w': 24, 'l': 38, 'border': '#00FF00'},
        'motorcycle': {'color': '#E57C23', 'w': 10, 'l': 20, 'border': '#00FF00'},
        'bus': {'color': '#EBB02D', 'w': 30, 'l': 65, 'border': '#00FF00'},
        'truck': {'color': '#54B435', 'w': 28, 'l': 58, 'border': '#00FF00'}
    }
    
    # Deterministic generation based on vehicle counts to prevent jumping positions
    generated_vehicles = []
    
    # Distribute the vehicles among the lanes
    vehicle_pool = []
    for v_type, num in counts.items():
        vehicle_pool.extend([v_type] * num)
        
    random.seed(42) # Fixed seed for stable positions in drawing
    random.shuffle(vehicle_pool)
    
    lane_occupations = {i: 0 for i in range(len(lanes))}
    
    for v_type in vehicle_pool:
        # Choose a lane
        lane_idx = random.randint(0, len(lanes)-1)
        lane = lanes[lane_idx]
        preset = vehicle_presets[v_type]
        
        # Position along the lane
        spacing = lane_occupations[lane_idx]
        if lane['dir'] == 'vertical_south':
            y = lane['y_range'][0] + spacing
            if y + preset['l'] > lane['y_range'][1] + 200: continue # Overflow limit
            x = lane['center_x'] - preset['w']//2
            box = [x, y, x + preset['w'], y + preset['l']]
            lane_occupations[lane_idx] += preset['l'] + 15
        elif lane['dir'] == 'vertical_north':
            y = lane['y_range'][1] - spacing - preset['l']
            if y < lane['y_range'][0] - 200: continue
            x = lane['center_x'] - preset['w']//2
            box = [x, y, x + preset['w'], y + preset['l']]
            lane_occupations[lane_idx] += preset['l'] + 15
        elif lane['dir'] == 'horizontal_east':
            x = lane['x_range'][0] + spacing
            if x + preset['l'] > lane['x_range'][1] + 200: continue
            y = lane['center_y'] - preset['w']//2
            box = [x, y, x + preset['l'], y + preset['w']]
            lane_occupations[lane_idx] += preset['l'] + 15
        else: # horizontal_west
            x = lane['x_range'][1] - spacing - preset['l']
            if x < lane['x_range'][0] - 200: continue
            y = lane['center_y'] - preset['w']//2
            box = [x, y, x + preset['l'], y + preset['w']]
            lane_occupations[lane_idx] += preset['l'] + 15
            
        generated_vehicles.append({
            'type': v_type,
            'box': box,
            'color': preset['color'],
            'border': preset['border']
        })
        
    # Draw the vehicles on canvas
    for v in generated_vehicles:
        # Draw vehicle body
        draw.rectangle(v['box'], fill=v['color'])
        
        # Draw wheels (dark gray squares)
        bx = v['box']
        draw.rectangle([bx[0]-2, bx[1]+4, bx[0], bx[1]+10], fill="#111111")
        draw.rectangle([bx[2], bx[1]+4, bx[2]+2, bx[1]+10], fill="#111111")
        draw.rectangle([bx[0]-2, bx[3]-10, bx[0], bx[3]-4], fill="#111111")
        draw.rectangle([bx[2], bx[3]-10, bx[2]+2, bx[3]-4], fill="#111111")
        
        # Draw YOLO green bounding box (slightly larger than vehicle)
        bbox = [bx[0]-4, bx[1]-4, bx[2]+4, bx[3]+4]
        draw.rectangle(bbox, outline=v['border'], width=2)
        
        # Bounding Box Tag Label
        conf = round(random.uniform(0.85, 0.99), 2)
        label_text = f"{v['type']} {conf}"
        draw.rectangle([bbox[0], bbox[1]-12, bbox[0]+len(label_text)*6, bbox[1]], fill="#00FF00")
        draw.text((bbox[0]+2, bbox[1]-12), label_text, fill="#000000")

    # 3. HUD Overlay (Smart Analytics Panel)
    # Semi-transparent dark background for stats in top left
    draw.rectangle([10, 10, 240, 115], fill=(0, 0, 0, 190), outline="#00FF00", width=1)
    
    # Telemetry text lines
    draw.text((18, 16), "SMART CAMERA: IN-DL-09", fill="#00FF00")
    draw.text((18, 33), f"Total Vehicles: {detection_data['total_count']}", fill="#FFFFFF")
    draw.text((18, 50), f"Queue Length: {detection_data['queue_length_meters']} m", fill="#FFFFFF")
    
    # Congestion status flag
    congestion_status = "STABLE FLOW"
    status_color = "#54B435"
    if detection_data['queue_length_meters'] > 40:
        congestion_status = "SEVERE CONGESTION"
        status_color = "#FF3333"
    elif detection_data['queue_length_meters'] > 20:
        congestion_status = "HEAVY TRAFFIC"
        status_color = "#FFCC00"
        
    draw.text((18, 67), f"Status: {congestion_status}", fill=status_color)
    
    # Recommended speed based on queue length
    rec_speed = 60
    if congestion_status == "SEVERE CONGESTION":
        rec_speed = 20
    elif congestion_status == "HEAVY TRAFFIC":
        rec_speed = 35
    draw.text((18, 84), f"Recommended Speed: {rec_speed} km/h", fill="#00E5FF")
    
    # Timestamp overlay
    timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S")
    draw.text((18, 101), f"Time: {timestamp_str}", fill="#AAAAAA")

    return image
