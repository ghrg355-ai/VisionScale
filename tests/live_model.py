"""Real local Ollama smoke check; no mock responses."""
import os
from private_ai.models.private_ai import installed_models,respond
def main():
    model=os.environ["VISION_MODEL"]
    assert model in installed_models()
    result=respond("Reply with a short greeting.",model)
    assert result["status"]=="ok" and isinstance(result["message"],str) and result["message"].strip()
if __name__=="__main__": main()
