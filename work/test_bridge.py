import io
import json
import struct
import unittest
from unittest.mock import Mock, patch

import bridge
from register_bridge import extension_origin


def frame(obj):
    body = json.dumps(obj).encode()
    return io.BytesIO(struct.pack("<I", len(body)) + body)


class BridgeTests(unittest.TestCase):
    def test_origin(self):
        self.assertEqual(extension_origin(), "chrome-extension://jpbedljdkikpigehhlbaekalhgeedlbg/")

    def test_video_only(self):
        self.assertEqual(bridge.receive(frame({"id": "abcdeFG_123"})), "abcdeFG_123")
        for v in ["../file", "https://example.org/", "", "a"*257, 1, None]:
            with self.assertRaises(ValueError):
                bridge.receive(frame({"id": v}))

    def test_generation_and_chunking(self):
        vid = "abcdeFG_123"
        status = dict(id=vid, phase="running", msg="处理中", progress=51, library=[])
        ready = dict(status, library=[{"id": vid}], phase="done")
        rows = [dict(a=i, b=i+1, zh="你好", ja="こんにちは") for i in range(301)]
        messages = []
        with patch.object(bridge, "session") as session, \
             patch.object(bridge, "status", side_effect=[status, status, ready]), \
             patch.object(bridge.time, "sleep"), \
             patch.object(bridge, "send", side_effect=messages.append):
            session.post.return_value = Mock(status_code=200)
            session.post.return_value.json.return_value = {"ready": False}
            session.get.return_value.json.return_value = rows
            bridge.deliver(vid)
        self.assertEqual(messages[0]["progress"], 51)
        self.assertEqual([len(m["rows"]) for m in messages[1:-1]], [150,150,1])
        self.assertEqual(messages[-1], {"type": "done", "cached": False, "count": 301})

    def test_different_job_does_not_mix_videos(self):
        state = dict(id="different12", phase="running", library=[])
        with patch.object(bridge, "session") as session, patch.object(bridge, "status", return_value=state):
            session.post.return_value = Mock(status_code=409)
            session.post.return_value.json.return_value = {"error": "已有视频正在处理。"}
            with self.assertRaisesRegex(RuntimeError, "其他视频"):
                bridge.deliver("abcdeFG_123")
            session.get.assert_not_called()
