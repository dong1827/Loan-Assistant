import os 
from twilio.rest import Client
from dotenv import load_dotenv


load_dotenv()

TOKEN = os.environ["TWILIO_AUTH_TOKEN"]
SID = os.environ["TWILIO_SID"]
PHONE_NBR = "+17657521259"

client = Client(SID, TOKEN)

call = client.calls.create(
    url="https://a64e3642c99e.ngrok-free.app/voice",
    to="+16478986202",
    from_="+17657521259"
)

print(call.sid)