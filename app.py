from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI
import firebase_admin
from firebase_admin import credentials, firestore
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Initialize Firebase Admin
cred = credentials.Certificate("serviceAccountKey.json")  # Ensure this file exists
firebase_admin.initialize_app(cred)
db = firestore.client()

# Set your API key from environment variable
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY not found in environment variables. Check .env file.")

# Initialize OpenAI client
client = OpenAI(api_key=OPENAI_API_KEY)

app = Flask(__name__)
CORS(app)

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    user_message = data.get("message", "")
    user_id = data.get("userId", "")

    if not user_message.strip():
        return jsonify({"response": "Please enter a message."}), 400
    if not user_id:
        return jsonify({"response": "User ID is required."}), 400

    try:
        # Store user message in Firestore
        db.collection('users').document(user_id).collection('messages').add({
            'sender': 'user',
            'text': user_message,
            'timestamp': firestore.SERVER_TIMESTAMP
        })

        # Get OpenAI response
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "user", "content": user_message}
            ]
        )
        bot_reply = response.choices[0].message.content

        # Store bot response in Firestore
        db.collection('users').document(user_id).collection('messages').add({
            'sender': 'bot',
            'text': bot_reply,
            'timestamp': firestore.SERVER_TIMESTAMP
        })

        return jsonify({"response": bot_reply})

    except Exception as e:
        return jsonify({"response": f"Error: {str(e)}"}), 500

@app.route('/ping', methods=['GET'])
def ping():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)