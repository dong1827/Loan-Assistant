import numpy as np
import audioop
import base64
from piper import PiperVoice, SynthesisConfig


voice = PiperVoice.load("en_US-bryce-medium.onnx")
syn_config = SynthesisConfig(
    length_scale=0.8,
    noise_scale=1.0,
    noise_w_scale=1.0
)

TARGET_SAMPLE_RATE = 8000
BYTES_PER_SAMPLE = 2
ORIG_RATE = 22050
FRAME_MS = 20
FRAME_SIZE = int(TARGET_SAMPLE_RATE * FRAME_MS / 1000)


def generate(text):
    # 1. Synthesize (Returns 22050Hz 16-bit PCM)
    audio = voice.synthesize(text, syn_config=syn_config)
    pcm_bytes = b"".join(chunk.audio_int16_bytes for chunk in audio)
    
    # 2. Convert bytes to a numpy array for better processing
    audio_data = np.frombuffer(pcm_bytes, dtype=np.int16)
    
    # 3. High-Quality Resample (22050 -> 8000)
    # We calculate the new number of samples
    number_of_samples = int(len(audio_data) * TARGET_SAMPLE_RATE / ORIG_RATE)
    resampled_data = np.interp(
        np.linspace(0, len(audio_data), number_of_samples),
        np.arange(len(audio_data)),
        audio_data
    ).astype(np.int16)
    
    # 4. Convert back to bytes and then to Mu-law
    pcm_8k = resampled_data.tobytes()
    ulaw_8k = audioop.lin2ulaw(pcm_8k, BYTES_PER_SAMPLE)
    
    # 5. Chunking (160 bytes = 20ms of Mu-law)
    frames = []
    for i in range(0, len(ulaw_8k), 160):
        chunk = ulaw_8k[i:i + 160]
        if len(chunk) < 160:
            # Pad the last chunk with silence (0xFF in Mu-law)
            chunk = chunk.ljust(160, b'\xff')
        frames.append(base64.b64encode(chunk).decode("utf-8"))
        
    return frames