import io, unittest
from unittest.mock import patch
from private_ai.communication.token_streamer import stream_response

class StreamingTests(unittest.TestCase):
    def test_chunks(self):
        chunks=[]
        body=b'{"response":"Hello","done":false}\n{"response":" world","done":true}\n'
        with patch("urllib.request.urlopen",return_value=io.BytesIO(body)):
            result=stream_response("Hi","test",lambda text: chunks.append(text) or True)
        self.assertEqual(chunks,["Hello","Hello world"])
        self.assertEqual(result,{"status":"ok","message":"Hello world"})

    def test_interrupted(self):
        with patch("urllib.request.urlopen",return_value=io.BytesIO(b'{"response":"partial"}\n')):
            self.assertEqual(stream_response("Hi","test",lambda text: True),{"status":"error","message":"partial"})

    def test_cancel(self):
        with patch("urllib.request.urlopen",return_value=io.BytesIO(b'{"response":"first"}\n{"response":"second","done":true}\n')):
            self.assertEqual(stream_response("Hi","test",lambda text: False),{"status":"error","message":"first"})
