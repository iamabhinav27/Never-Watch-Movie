"""Lightweight MiniLM encoder for cloud deployment."""

import numpy as np
import onnxruntime as ort

from tokenizers import Tokenizer, Truncation
from huggingface_hub import hf_hub_download


class ONNXEncoder:

    MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
    MODEL_FILE = "onnx/model_quint8_avx2.onnx"

    def __init__(self):

        model_path = hf_hub_download(
            repo_id=self.MODEL_NAME,
            filename=self.MODEL_FILE,
            local_files_only=True
        )

        tokenizer_path = hf_hub_download(
            repo_id=self.MODEL_NAME,
            filename="tokenizer.json",
            local_files_only=True
        )

        tokenizer = Tokenizer.from_file(tokenizer_path)
        tokenizer.truncation = Truncation(max_length=256)

        self.tokenizer = tokenizer.compile()

        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1

        self.session = ort.InferenceSession(
            model_path,
            sess_options=options,
            providers=["CPUExecutionProvider"]
        )

    def encode(
        self,
        text,
        normalize_embeddings=True,
        convert_to_numpy=True
    ):

        encoded = self.tokenizer.encode(text)

        inputs = {
            "input_ids": np.array(
                [encoded.ids], dtype=np.int64
            ),
            "attention_mask": np.array(
                [encoded.attention_mask], dtype=np.int64
            ),
            "token_type_ids": np.array(
                [encoded.type_ids], dtype=np.int64
            )
        }

        feed = {
            item.name: inputs[item.name]
            for item in self.session.get_inputs()
        }

        output = self.session.run(None, feed)[0]

        mask = inputs["attention_mask"][..., None]

        embedding = (
            (output * mask).sum(axis=1)
            / np.maximum(mask.sum(axis=1), 1e-9)
        )[0].astype(np.float32)

        if normalize_embeddings:
            norm = np.linalg.norm(embedding)
            embedding /= max(float(norm), 1e-12)

        if embedding.shape != (384,):
            raise ValueError("Invalid embedding dimension")

        if not np.isfinite(embedding).all():
            raise ValueError("Invalid embedding values")

        return embedding