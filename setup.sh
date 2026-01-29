#!/bin/bash

# KYC Identity Verification System - Setup Script

echo "================================================"
echo "KYC Identity Verification System - Setup"
echo "================================================"
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version

if [ $? -ne 0 ]; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

echo ""

# Create virtual environment (optional but recommended)
echo "Would you like to create a virtual environment? (recommended)"
read -p "Create venv? (y/n): " create_venv

if [ "$create_venv" = "y" ] || [ "$create_venv" = "Y" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    
    echo "Activating virtual environment..."
    source venv/bin/activate
    
    echo "Virtual environment created and activated!"
    echo ""
fi

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "Error: Failed to install dependencies"
    exit 1
fi

echo ""
echo "Dependencies installed successfully!"
echo ""

# Create output directories
echo "Creating output directories..."
mkdir -p outputs
mkdir -p audit_logs

echo "Output directories created!"
echo ""

# Check for API key
echo "================================================"
echo "Configuration"
echo "================================================"
echo ""

if [ -z "$FIREWORKS_API_KEY" ]; then
    echo "⚠️  FIREWORKS_API_KEY environment variable is not set"
    echo ""
    echo "Please set your Fireworks API key:"
    echo ""
    echo "  export FIREWORKS_API_KEY='your_api_key_here'"
    echo ""
    echo "Or add it to your ~/.bashrc or ~/.zshrc file:"
    echo ""
    echo "  echo 'export FIREWORKS_API_KEY=\"your_api_key_here\"' >> ~/.bashrc"
    echo ""
else
    echo "✓ FIREWORKS_API_KEY is set"
    echo ""
fi

# Check for input files
echo "================================================"
echo "Input Documents"
echo "================================================"
echo ""

if [ -d "inputs" ]; then
    file_count=$(find inputs -type f \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.png" \) | wc -l | tr -d ' ')
    
    if [ "$file_count" -gt 0 ]; then
        echo "✓ Found $file_count document image(s) in inputs/ directory"
        echo ""
        echo "Files:"
        find inputs -type f \( -iname "*.jpg" -o -iname "*.jpeg" -o -iname "*.png" \) -exec basename {} \;
    else
        echo "⚠️  No document images found in inputs/ directory"
        echo ""
        echo "Please add your identity document images (passport, driver's license)"
        echo "to the inputs/ directory before running the processor."
    fi
else
    echo "⚠️  inputs/ directory not found"
    mkdir -p inputs
    echo "Created inputs/ directory"
    echo ""
    echo "Please add your identity document images to inputs/"
fi

echo ""
echo "================================================"
echo "Setup Complete!"
echo "================================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Set your Fireworks API key (if not already set):"
echo "   export FIREWORKS_API_KEY='your_api_key_here'"
echo ""
echo "2. Add document images to the inputs/ directory"
echo ""
echo "3. Run the document processor:"
echo "   python process_documents.py"
echo ""
echo "Results will be saved to outputs/"
echo "Audit logs will be saved to audit_logs/"
echo ""
echo "================================================"

