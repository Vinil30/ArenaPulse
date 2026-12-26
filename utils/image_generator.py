import os
from io import BytesIO
from PIL import Image
from dotenv import load_dotenv
from huggingface_hub import InferenceClient

load_dotenv()


class ImageforArenaPulse:
    def __init__(self):
        self.api_key = os.environ.get("HF_API_KEY")
        if not self.api_key:
            raise ValueError("HF_API_KEY not found")

        # (provider, model) pairs, tried in order. "auto" lets Hugging Face pick
        # a provider that currently serves the model.
        self.backends = [
            ("auto", "black-forest-labs/FLUX.1-schnell"),
            ("hf-inference", "stabilityai/stable-diffusion-3-medium-diffusers"),
        ]

    def generate_image_arena(self, prompt: str, max_retries: int = 2):
        if not prompt or not prompt.strip():
            raise ValueError("Image prompt is empty")

        errors = []
        for attempt in range(max_retries):
            for provider, model in self.backends:
                try:
                    print(f"Generating image with {model} (attempt {attempt+1}/{max_retries})...")
                    client = InferenceClient(provider=provider, api_key=self.api_key)
                    # Returns a PIL.Image
                    return client.text_to_image(
                        prompt=prompt,
                        model=model,
                        height=1280,
                        width=720,
                    )
                except Exception as e:
                    print(f"Attempt {attempt+1} with {model} failed: {e}")
                    errors.append(f"{model}: {e}")

        raise RuntimeError("Image generation failed. " + " | ".join(errors[-len(self.backends):]))
