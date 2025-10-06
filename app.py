import os
import base64
import requests
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# --- Gemini API configuration ---
# NOTE: Replace with your actual key (the one you provided is visible here)
API_KEY = "AIzaSyDlfEh91yCnZQlt1Q8bq28ShEmxgkb_MRI"
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image-preview:generateContent?key="

# --- Map product IDs to local static images (UNCHANGED) ---
PRODUCT_MAP = {
    "cup": "static/Paper_Cup.jpeg",
    "white_cup": "static/white_cup.webp",
    "bag": "static/Paper_Bag.jpeg",
    "paper_bowl": "static/bowl.jpeg",
    "meal_box": "static/Meal_Box.png",
    "wrapping_paper": "static/wrapping_paper.jpeg",
    "paper_napkin": "static/paper_napkin.jpeg"
}

# Generic Gemini prompt for initial mockups (UNCHANGED)
GENERIC_PROMPT = (
    "Blend the logo onto this product. Ensure the logo is integrated realistically with proper "
    "lighting, shadows, and texture. Add minimal design yourself according to the product and logo around "
    "the logo on whole product. "
    "Generate a high-quality image of the product with a simple,set prduct color if it is nessacry,according to logo n "
    " clean background that does not distract from the product. Ensure the focus is entirely on the product, with soft lighting and realistic shadows, making it visually appealing and professional. "
)

# Product-specific prompts (Kept for completeness) (UNCHANGED)
PRODUCT_PROMPTS = {
    "cup": "Generate a high-quality photo of a paper coffee cup with this logo on it, featuring soft studio lighting and a clean background.",
    "bag": "Make a mockup of a paper bag with overlay of given logo. It should look realistic and the logo should look big according to the bag. Make whole bag according to logo background and do styling in whole bag.",
    "paper_bowl": "Render a clear, top-down photo of a paper food bowl with this logo on the side. The scene should be set in a bright, modern cafe.",
    "white_cup": "Produce a minimalist, high-resolution image of a sleek white cup with this logo, using soft shadows and natural light.",
    "meal_box": "Generate a high-quality photo of a meal box with this logo on it,featuring soft studio lighting and a clean background ,realistic look ",
    #  "wrapping_paper":"high-quality photo of a wrapping paper with logos on it ,and impersive and realistic image , and also print small logos on it ",
    # "wrapping_papper": "A photorealistic, top-down view of wrapping paper. Apply the **uploaded logo** as a seamless, repetitive, all-over pattern covering the entire paper. Preserve the paper's original texture, lighting, and background environment.",
    # "wrapping_paper": "Create a high-quality mockup of the wrapping paper. Your only task is to integrate the uploaded logo file as a small, repeated, **seamless pattern** that covers the entire surface of the paper. **Do not add any large or central logo, watermark, or text anywhere else on the paper.** The final result must be a realistic, textured image showing only the repeated small logo pattern on the wrapping paper."
    "wrapping_paper":"Create a seamless repeating pattern design with a small elegant logo, evenly distributed across the entire surface. The logo should be clean, minimal, and professional, suitable for premium product packaging (like tissues, cups, or paper bags). The design should have subtle spacing so the pattern looks balanced and high-end, similar to luxury brand prints. No background color, only the logo pattern in a single embossed style.",
    
    "paper_napkin": "design according to professinal paper napkin, "
}


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/generate-mockup", methods=["POST"])
def generate_mockup():
    try:
        data = request.get_json()
        product_name = data.get("product_name")
        logo_b64 = data.get("logo_b64")
        # ⚠️ NEW: Get the MIME type from the frontend for ANY file upload
        logo_mime_type = data.get("logo_mime_type", "image/png") 
        user_design_prompt = data.get("design_prompt", "").strip()

        if not product_name or not logo_b64:
            return jsonify({"error": "Missing product name or logo"}), 400

        product_image_path = PRODUCT_MAP.get(product_name)
        if not product_image_path or not os.path.exists(product_image_path):
            return jsonify({"error": f"Product image not found: {product_name}"}), 400

        # Read product image as base64
        with open(product_image_path, "rb") as f:
            product_b64 = base64.b64encode(f.read()).decode("utf-8")
        
        # Determine product image MIME type (assuming based on file extension)
        # We need this to be accurate, so let's check the path extension
        product_mime_type = "image/jpeg" # Default to JPEG, but check for webp and png
        if product_image_path.endswith(".webp"):
            product_mime_type = "image/webp"
        elif product_image_path.endswith(".png"):
            product_mime_type = "image/png"


        # Construct the final prompt: User prompt overrides/prepends generic one
        final_prompt = f"{user_design_prompt}. {GENERIC_PROMPT}" if user_design_prompt else GENERIC_PROMPT

        # Prepare Gemini API payload
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": final_prompt},  # Use the combined or generic prompt
                        {
                            "inlineData": {
                                # ⚠️ IMPORTANT: Use the determined product MIME type
                                "mimeType": product_mime_type, 
                                "data": product_b64
                            }
                        },
                        {
                            "inlineData": {
                                # ⚠️ CRITICAL CHANGE: Use the dynamic MIME type for the logo
                                "mimeType": logo_mime_type,  
                                "data": logo_b64
                            }
                        }
                    ]
                }
            ],
            "generationConfig": {
                "responseModalities": ["IMAGE"]
            }
        }

        headers = {"Content-Type": "application/json"}
        response = requests.post(f"{API_URL}{API_KEY}", json=payload, headers=headers)
        response.raise_for_status()
        result = response.json()

        candidates = result.get("candidates", [])
        if not candidates:
            return jsonify({"error": "No image generated from Gemini"}), 500

        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts or "inlineData" not in parts[0]:
            return jsonify({"error": "No inlineData found in Gemini response"}), 500

        img_b64 = parts[0]["inlineData"]["data"]

        return jsonify({"image_b64": img_b64, "message": "Mockup generated successfully!"})

    except requests.exceptions.RequestException as e:
        print("❌ Gemini API request failed:", e)
        return jsonify({"error": f"API request failed: {e}"}), 500
    except Exception as e:
        print("❌ Backend error:", e)
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)