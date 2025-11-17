#!/usr/bin/env python3
"""
Simple camera test script to demonstrate the system is working
"""

import cv2
import numpy as np
from pypylon import pylon
import time

def main():
    print("=== AI 3D Vision System - Simple Camera Test ===")
    
    try:
        # Check available cameras
        devices = pylon.TlFactory.GetInstance().EnumerateDevices()
        print(f"Found {len(devices)} camera(s)")
        
        if len(devices) == 0:
            print("No cameras found!")
            return
        
        # Get camera info
        camera_info = devices[0]
        print(f"Camera Model: {camera_info.GetModelName()}")
        print(f"Camera Serial: {camera_info.GetSerialNumber()}")
        
        # Create camera
        camera = pylon.InstantCamera(pylon.TlFactory.GetInstance().CreateFirstDevice())
        camera.Open()
        
        print("Camera opened successfully!")
        
        # Configure camera
        try:
            camera.Width.SetValue(1920)
            camera.Height.SetValue(1080)
            print("Resolution set to 1920x1080")
        except:
            print("Using default resolution")
        
        # Start grabbing
        camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
        print("Camera started grabbing...")
        
        # Capture 5 frames
        for i in range(5):
            print(f"Capturing frame {i+1}/5...")
            
            # Grab frame
            grab_result = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
            
            if grab_result.GrabSucceeded():
                # Convert to OpenCV format
                image = grab_result.Array
                print(f"   Frame captured: {image.shape}")
                
                # Save frame
                filename = f"test_frame_{i+1}.jpg"
                cv2.imwrite(filename, image)
                print(f"   Saved as: {filename}")
            else:
                print(f"   Frame {i+1} failed to capture")
            
            grab_result.Release()
            time.sleep(0.5)
        
        # Stop grabbing
        camera.StopGrabbing()
        camera.Close()
        
        print("Camera test completed successfully!")
        print("Check the current directory for test_frame_*.jpg files")
        
    except Exception as e:
        print(f"Error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())