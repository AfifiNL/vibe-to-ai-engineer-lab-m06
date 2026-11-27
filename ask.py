"""Ask the assistant one question and see what the helpdesk receives:   python ask.py "Can I return a lamp after three weeks?" """
import json
import sys

import assistant

data, note = assistant.reply(" ".join(sys.argv[1:]) or "Hello")
print(json.dumps(data, ensure_ascii=False))
print(note)
