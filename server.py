from gevent import monkey
monkey.patch_all()

from flask import Flask, request, Response
from flask_sock import Sock
import json, base64, numpy as np
import whisper
from langchain_ollama import ChatOllama
from langchain.messages import HumanMessage, AIMessage, SystemMessage
import time
from gevent import pywsgi
from twilio.rest import Client
from dotenv import load_dotenv
import os
import wave
from silence_detector import silence_detector
import generate_voice as gv
import audioop
import torch


app = Flask(__name__)
sock = Sock(app)

SERVER = "a64e3642c99e.ngrok-free.app"

load_dotenv()

TOKEN = os.environ["TWILIO_AUTH_TOKEN"]
SID = os.environ["TWILIO_SID"]
client = Client(SID, TOKEN)

with open("sys_prompt.txt", "r", encoding="utf-8") as f: 
    sys_prompt = f.read()

llm = ChatOllama(
    model = "qwen2.5:3b-instruct",
    temperature = 0,
    maxRetries = 2
)

model = whisper.load_model("turbo", device="cuda")

prompt = []
sd = silence_detector()

def save_wav(filename, audio_bytes, sample_rate=16000):
    pcm_data = audioop.ulaw2lin(audio_bytes, 2)
    converted_data, _ = audioop.ratecv(pcm_data, 2, 1, 8000, 16000, None)

    with wave.open(filename, "wb") as wf:
        wf.setnchannels(1)            # mono
        wf.setsampwidth(2)            # 16-bit PCM
        wf.setframerate(sample_rate)
        wf.writeframes(converted_data)

def send_frames(ws, stream_sid, frames):
    count = 0
    start_time = time.time()
    
    for frame in frames:
        ws.send(json.dumps({
            "event": "media",
            "streamSid": stream_sid,
            "media": {"payload": frame}
        }))
        count += 1
        
        scheduled_time = start_time + (count * 0.02)
        pause = scheduled_time - time.time()
        
        if pause > 0:
            time.sleep(pause)

@sock.route("/stream")
def handle_stream(ws):
    global prompt, sd
    prompt = [
        SystemMessage(sys_prompt),
        AIMessage("Hi, I'm a loan officer from X company. How are you doing today?")
    ]


    audio_buffers = []
    current_call_sid = ""
    while True:
        message = ws.receive()

        data = json.loads(message)
        if data["event"] == "start":
            current_call_sid = data["start"]["streamSid"]
            frames = gv.generate("Hi, I'm a loan officer from X company. How are you doing today?")
            send_frames(ws, current_call_sid, frames)
            while True:
                    stale_data = ws.receive(timeout=0) 
                    if stale_data is None:
                        break

        elif data["event"] == "media":
            chunk = base64.b64decode(data["media"]["payload"])
            audio_buffers.append(chunk)
            result = sd.detect(chunk)
            #Detected silence
            if result: 
                audio = b"".join(audio_buffers)
                audio_buffers = []
                save_wav("user.wav", audio)
                transcribed = model.transcribe("user.wav")
                user_text = transcribed["text"].strip()
                print(user_text)
                prompt.append(HumanMessage(user_text))
                bot_reply = llm.invoke(prompt).content
                prompt.append(AIMessage(bot_reply))
                frames = gv.generate(bot_reply)
                send_frames(ws, current_call_sid, frames)
                while True:
                    stale_data = ws.receive(timeout=0) 
                    if stale_data is None:
                        break

                if "bye" in bot_reply.lower():
                    ws.close()

@app.route("/voice", methods=["POST"])
def voice():
    global prompt

    response = f"""
    <Response>
        <Pause length="1"/>
        <Connect>
            <Stream url="wss://{SERVER}/stream"/>
        </Connect>
    </Response>
    """
    return Response(response, mimetype="text/xml")

if __name__ == "__main__":
    server = pywsgi.WSGIServer(
        ("0.0.0.0", 5000),
        app
    )

    print("Server running on port 5000")
    server.serve_forever()
