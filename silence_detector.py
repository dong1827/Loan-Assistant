import base64
import webrtcvad
import audioop

SAMPLE_RATE = 8000
FRAME_MS = 20
BYTES_PER_SAMPLE = 2  # 16-bit PCM
FRAME_SIZE = int(SAMPLE_RATE * FRAME_MS / 1000)

vad = webrtcvad.Vad(2)  # aggressiveness: 0–3
SILENCE_MS = 1200

class silence_detector: 
    def __init__(self):
        self.silence_frames = 0 
        self.has_spoken = False

    def detect(self, audio):
        pcm_audio = audioop.ulaw2lin(audio, BYTES_PER_SAMPLE)

        for i in range(0, len(pcm_audio), FRAME_SIZE * BYTES_PER_SAMPLE):
            frame = pcm_audio[i:i + FRAME_SIZE * BYTES_PER_SAMPLE]
            if len(frame) < FRAME_SIZE * BYTES_PER_SAMPLE:
                continue

            is_speech = vad.is_speech(frame, SAMPLE_RATE)

            if is_speech:
                self.has_spoken = True
                self.silence_frames = 0
            else:
                self.silence_frames += 1

            # 5. Silence detection
            if self.silence_frames * FRAME_MS >= SILENCE_MS:
                print("Silence detected")
                self.has_spoken = False
                self.silence_frames = 0
                return True
            
        return False