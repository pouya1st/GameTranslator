from pathlib import Path


class QuickMT:
    """Local-only CTranslate2 adapter. The caller supplies an unpacked model directory."""

    def __init__(self, directory: Path):
        import ctranslate2
        import sentencepiece

        directory = Path(directory)
        joint = directory / "joint.spm.model"
        source = joint if joint.is_file() else directory / "src.spm.model"
        target = joint if joint.is_file() else directory / "tgt.spm.model"
        if not all(p.is_file() for p in (directory / "model.bin", source, target)):
            raise FileNotFoundError("QuickMT needs model.bin and joint.spm.model or src/tgt.spm.model.")
        self.source = sentencepiece.SentencePieceProcessor(model_file=str(source))
        self.target = sentencepiece.SentencePieceProcessor(model_file=str(target))
        self.engine = ctranslate2.Translator(str(directory), device="cpu", compute_type="int8", inter_threads=1, intra_threads=2)

    def translate(self, text: str) -> str:
        if not text.strip():
            return ""
        tokens = self.source.encode(text, out_type=str) + ["</s>"]
        result = self.engine.translate_batch([tokens], beam_size=2, max_decoding_length=128, disable_unk=True)
        return self.target.decode(result[0].hypotheses[0])
