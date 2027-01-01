import numpy as np
import onnxruntime
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

class OnnxTextModel:
    """
    Runs a Hugging Face text model from the ONNX file in its own repository.
    PyTorch gives the same numbers, but needs more memory than a 512 MB server has.
    """
    def __init__(self, name: str, max_tokens: int, file: str = "onnx/model.onnx"):
        self.tokenizer = Tokenizer.from_file(hf_hub_download(name, "tokenizer.json"))
        self.tokenizer.enable_truncation(max_tokens)
        self.tokenizer.enable_padding()
        options = onnxruntime.SessionOptions()
        options.enable_cpu_mem_arena = False  # The arena never gives memory back
        self.session = onnxruntime.InferenceSession(
            hf_hub_download(name, file), options, providers=["CPUExecutionProvider"]
        )

    def run(self, texts: list):
        """Takes up to a few dozen texts or (text, text) pairs. Returns the model's output and the attention mask."""
        encoded = self.tokenizer.encode_batch(texts)
        mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        output = self.session.run(None, {
            "input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
            "attention_mask": mask,
            "token_type_ids": np.array([e.type_ids for e in encoded], dtype=np.int64),
        })[0]
        return output, mask
