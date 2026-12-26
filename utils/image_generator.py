import os
from io import BytesIO
from PIL import Image
from dotenv import load_dotenv
from huggingface_hub import InferenceClient
from utils.stock_image import fetch_stock_image

load_dotenv()


class ImageforArenaPulse:
    def __init__(self):
        self.api_key = os.environ.get("HF_API_KEY")

        # (provider, model) pairs, tried in order. "auto" lets Hugging Face pick
        # a provider that currently serves the model.
        self.backends = [
            ("auto", "black-forest-labs/FLUX.1-schnell"),
            ("hf-inference", "stabilityai/stable-diffusion-3-medium-diffusers"),
        ]

    def generate_image_arena(self, prompt: str, search=None, topic=None, max_retries: int = 2):
        if not prompt or not prompt.strip():
            raise ValueError("Image prompt is empty")

        backends = list(self.backends) if self.api_key else []
        for attempt in range(max_retries):
            for provider, model in list(backends):
                try:
                    print(f"Generating image with {model} (attempt {attempt+1}/{max_retries})...")
                    client = InferenceClient(provider=provider, api_key=self.api_key, timeout=60)
                    # Returns a PIL.Image
                    return client.text_to_image(
                        prompt=prompt,
                        model=model,
                        height=1280,
                        width=720,
                    )
                except Exception as e:
                    print(f"Attempt {attempt+1} with {model} failed: {e}")
                    # Bad token or no credits: retrying will not help
                    status = getattr(getattr(e, "response", None), "status_code", None)
                    if status in (401, 402, 403):
                        backends.remove((provider, model))

        print("AI image unavailable, using a free internet image instead")
        return fetch_stock_image(search=search, topic=topic)
