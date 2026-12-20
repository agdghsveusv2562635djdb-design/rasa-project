from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime, timedelta
import os
import secrets
import unicodedata
from database import init_db, get_db, generate_class_code

app = Flask(__name__)
app.secret_key = os.environ.get("RASA_SECRET_KEY", "rasa-stable-session-key-2026")

ALLOWED_IMAGE_EXTS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_AUDIO_EXTS = {'mp3', 'wav', 'ogg', 'm4a', 'webm'}

GROUP_STICKERS = [
    '\U0001F44D',  # ًں‘چ
    '\U0001F44F',  # ًں‘ڈ
    '\U0001F389',  # ًںژ‰
    '\U0001F4A1',  # ًں’،
    '\u2753',      # â‌“
    '\u2705',      # âœ…
    '\U0001F525',  # ًں”¥
    '\u2764\uFE0F',# â‌¤ï¸ڈ
    '\U0001F64F',  # ًں™ڈ
    '\U0001F3AF',  # ًںژ¯
]

GROUP_ROLES = {
    'member': 'ط¹ط¶ظˆ',
    'secretary': 'ط¯ط¨غŒط±',
    'deputy': 'ظ…ط¹ط§ظˆظ†',
    'admin': 'ظ…ط¯غŒط±',
}
GROUP_STAFF_ROLES = {'admin', 'deputy', 'secretary'}
GROUP_MANAGER_ROLES = {'admin', 'deputy'}

PERSIAN_WEEKDAYS = {
    0: 'ط¯ظˆط´ظ†ط¨ظ‡',
    1: 'ط³ظ‡â€Œط´ظ†ط¨ظ‡',
    2: 'ع†ظ‡ط§ط±ط´ظ†ط¨ظ‡',
    3: 'ظ¾ظ†ط¬â€Œط´ظ†ط¨ظ‡',
    4: 'ط¬ظ…ط¹ظ‡',
    5: 'ط´ظ†ط¨ظ‡',
    6: 'غŒع©â€Œط´ظ†ط¨ظ‡',
}

SCHOOL_TEXTBOOKS = {
    "ط¯ظˆط±ظ‡ ط§ط¨طھط¯ط§غŒغŒ": {
        "ظ¾ط§غŒظ‡ ع†ظ‡ط§ط±ظ…": [
            "ظپط§ط±ط³غŒ",
            "ظ†ع¯ط§ط±ط´ ظپط§ط±ط³غŒ",
            "ط±غŒط§ط¶غŒ",
            "ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
            "ظ…ط·ط§ظ„ط¹ط§طھ ط§ط¬طھظ…ط§ط¹غŒ",
            "ط¢ظ…ظˆط²ط´ ظ‚ط±ط¢ظ†",
            "ظ‡ط¯غŒظ‡â€Œظ‡ط§غŒ ط¢ط³ظ…ط§ظ†",
        ],
        "ظ¾ط§غŒظ‡ ظ¾ظ†ط¬ظ…": [
            "ظپط§ط±ط³غŒ",
            "ظ†ع¯ط§ط±ط´ ظپط§ط±ط³غŒ",
            "ط±غŒط§ط¶غŒ",
            "ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
            "ظ…ط·ط§ظ„ط¹ط§طھ ط§ط¬طھظ…ط§ط¹غŒ",
            "ط¢ظ…ظˆط²ط´ ظ‚ط±ط¢ظ†",
            "ظ‡ط¯غŒظ‡â€Œظ‡ط§غŒ ط¢ط³ظ…ط§ظ†",
        ],
        "ظ¾ط§غŒظ‡ ط´ط´ظ…": [
            "ظپط§ط±ط³غŒ",
            "ظ†ع¯ط§ط±ط´ ظپط§ط±ط³غŒ",
            "ط±غŒط§ط¶غŒ",
            "ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
            "ظ…ط·ط§ظ„ط¹ط§طھ ط§ط¬طھظ…ط§ط¹غŒ",
            "ط¢ظ…ظˆط²ط´ ظ‚ط±ط¢ظ†",
            "ظ‡ط¯غŒظ‡â€Œظ‡ط§غŒ ط¢ط³ظ…ط§ظ†",
        ],
    },
    "ط¯ظˆط±ظ‡ ظ…طھظˆط³ط·ظ‡ ط§ظˆظ„": {
        "ظ¾ط§غŒظ‡ ظ‡ظپطھظ…": [
            "ظپط§ط±ط³غŒ",
            "ظ†ع¯ط§ط±ط´",
            "ط±غŒط§ط¶غŒ",
            "ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
            "ظ…ط·ط§ظ„ط¹ط§طھ ط§ط¬طھظ…ط§ط¹غŒ",
            "ط¹ط±ط¨غŒ",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ع©طھط§ط¨ ع©ط§ط± ط§ظ†ع¯ظ„غŒط³غŒ",
            "ظ¾غŒط§ظ…â€Œظ‡ط§غŒ ط¢ط³ظ…ط§ظ†",
            "ظ‚ط±ط¢ظ†",
            "طھظپع©ط± ظˆ ط³ط¨ع© ط²ظ†ط¯ع¯غŒ",
            "ع©ط§ط± ظˆ ظپظ†ط§ظˆط±غŒ",
            "ظپط±ظ‡ظ†ع¯ ظˆ ظ‡ظ†ط±",
        ],
        "ظ¾ط§غŒظ‡ ظ‡ط´طھظ…": [
            "ظپط§ط±ط³غŒ",
            "ظ†ع¯ط§ط±ط´",
            "ط±غŒط§ط¶غŒ",
            "ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
            "ظ…ط·ط§ظ„ط¹ط§طھ ط§ط¬طھظ…ط§ط¹غŒ",
            "ط¹ط±ط¨غŒ",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ع©طھط§ط¨ ع©ط§ط± ط§ظ†ع¯ظ„غŒط³غŒ",
            "ظ¾غŒط§ظ…â€Œظ‡ط§غŒ ط¢ط³ظ…ط§ظ†",
            "ظ‚ط±ط¢ظ†",
            "طھظپع©ط± ظˆ ط³ط¨ع© ط²ظ†ط¯ع¯غŒ",
            "ع©ط§ط± ظˆ ظپظ†ط§ظˆط±غŒ",
            "ظپط±ظ‡ظ†ع¯ ظˆ ظ‡ظ†ط±",
        ],
        "ظ¾ط§غŒظ‡ ظ†ظ‡ظ…": [
            "ظپط§ط±ط³غŒ",
            "ظ†ع¯ط§ط±ط´",
            "ط±غŒط§ط¶غŒ",
            "ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
            "ظ…ط·ط§ظ„ط¹ط§طھ ط§ط¬طھظ…ط§ط¹غŒ",
            "ط¹ط±ط¨غŒ",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ع©طھط§ط¨ ع©ط§ط± ط§ظ†ع¯ظ„غŒط³غŒ",
            "ظ¾غŒط§ظ…â€Œظ‡ط§غŒ ط¢ط³ظ…ط§ظ†",
            "ظ‚ط±ط¢ظ†",
            "ط¢ظ…ط§ط¯ع¯غŒ ط¯ظپط§ط¹غŒ",
            "ع©ط§ط± ظˆ ظپظ†ط§ظˆط±غŒ",
            "ظپط±ظ‡ظ†ع¯ ظˆ ظ‡ظ†ط±",
        ],
    },
    "ط¯ظˆط±ظ‡ ظ…طھظˆط³ط·ظ‡ ط¯ظˆظ…": {
        "ظ¾ط§غŒظ‡ ط¯ظ‡ظ…": {
            "ط±ط´طھظ‡ ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط±غŒط§ط¶غŒ",
                "ط²غŒط³طھâ€Œط´ظ†ط§ط³غŒ",
                "ظپغŒط²غŒع©",
                "ط´غŒظ…غŒ",
                "ط¢ط²ظ…ط§غŒط´ع¯ط§ظ‡ ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
                "ط¬ط؛ط±ط§ظپغŒط§غŒ ط§غŒط±ط§ظ†",
            ],
            "ط±ط´طھظ‡ ط±غŒط§ط¶غŒ ظپغŒط²غŒع©": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط±غŒط§ط¶غŒ",
                "ظ‡ظ†ط¯ط³ظ‡",
                "ظپغŒط²غŒع©",
                "ط´غŒظ…غŒ",
                "ط¢ط²ظ…ط§غŒط´ع¯ط§ظ‡ ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
                "ط¬ط؛ط±ط§ظپغŒط§غŒ ط§غŒط±ط§ظ†",
            ],
            "ط±ط´طھظ‡ ط¹ظ„ظˆظ… ط§ظ†ط³ط§ظ†غŒ": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ ط§ط®طھطµط§طµغŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط±غŒط§ط¶غŒ ظˆ ط¢ظ…ط§ط±",
                "ط¹ظ„ظˆظ… ظˆ ظپظ†ظˆظ† ط§ط¯ط¨غŒ",
                "ط¬ط§ظ…ط¹ظ‡â€Œط´ظ†ط§ط³غŒ",
                "ط§ظ‚طھطµط§ط¯",
                "ظ…ظ†ط·ظ‚",
                "طھط§ط±غŒط®",
                "ط¬ط؛ط±ط§ظپغŒط§غŒ ط§غŒط±ط§ظ†",
            ],
        },
        "ظ¾ط§غŒظ‡ غŒط§ط²ط¯ظ‡ظ…": {
            "ط±ط´طھظ‡ ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط±غŒط§ط¶غŒ",
                "ط²غŒط³طھâ€Œط´ظ†ط§ط³غŒ",
                "ظپغŒط²غŒع©",
                "ط´غŒظ…غŒ",
                "ط¢ط²ظ…ط§غŒط´ع¯ط§ظ‡ ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ",
                "ط²ظ…غŒظ†â€Œط´ظ†ط§ط³غŒ",
                "ط§ظ†ط³ط§ظ† ظˆ ظ…ط­غŒط· ط²غŒط³طھ",
            ],
            "ط±ط´طھظ‡ ط±غŒط§ط¶غŒ ظپغŒط²غŒع©": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط­ط³ط§ط¨ط§ظ†",
                "ظ‡ظ†ط¯ط³ظ‡",
                "ط¢ظ…ط§ط± ظˆ ط§ط­طھظ…ط§ظ„",
                "ظپغŒط²غŒع©",
                "ط´غŒظ…غŒ",
                "ط²ظ…غŒظ†â€Œط´ظ†ط§ط³غŒ",
                "ط§ظ†ط³ط§ظ† ظˆ ظ…ط­غŒط· ط²غŒط³طھ",
            ],
            "ط±ط´طھظ‡ ط¹ظ„ظˆظ… ط§ظ†ط³ط§ظ†غŒ": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ ط§ط®طھطµط§طµغŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط±غŒط§ط¶غŒ ظˆ ط¢ظ…ط§ط±",
                "ط¹ظ„ظˆظ… ظˆ ظپظ†ظˆظ† ط§ط¯ط¨غŒ",
                "ط¬ط§ظ…ط¹ظ‡â€Œط´ظ†ط§ط³غŒ",
                "ط±ظˆط§ظ†â€Œط´ظ†ط§ط³غŒ",
                "ظپظ„ط³ظپظ‡",
                "طھط§ط±غŒط®",
                "ط¬ط؛ط±ط§ظپغŒط§",
            ],
        },
        "ظ¾ط§غŒظ‡ ط¯ظˆط§ط²ط¯ظ‡ظ…": {
            "ط±ط´طھظ‡ ط¹ظ„ظˆظ… طھط¬ط±ط¨غŒ": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط±غŒط§ط¶غŒ",
                "ط²غŒط³طھâ€Œط´ظ†ط§ط³غŒ",
                "ظپغŒط²غŒع©",
                "ط´غŒظ…غŒ",
                "ط³ظ„ط§ظ…طھ ظˆ ط¨ظ‡ط¯ط§ط´طھ",
                "ظ‡ظˆغŒطھ ط§ط¬طھظ…ط§ط¹غŒ",
            ],
            "ط±ط´طھظ‡ ط±غŒط§ط¶غŒ ظپغŒط²غŒع©": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط­ط³ط§ط¨ط§ظ†",
                "ظ‡ظ†ط¯ط³ظ‡",
                "ط±غŒط§ط¶غŒط§طھ ع¯ط³ط³طھظ‡",
                "ظپغŒط²غŒع©",
                "ط´غŒظ…غŒ",
                "ط³ظ„ط§ظ…طھ ظˆ ط¨ظ‡ط¯ط§ط´طھ",
                "ظ‡ظˆغŒطھ ط§ط¬طھظ…ط§ط¹غŒ",
            ],
            "ط±ط´طھظ‡ ط¹ظ„ظˆظ… ط§ظ†ط³ط§ظ†غŒ": [
                "ظپط§ط±ط³غŒ",
                "ظ†ع¯ط§ط±ط´",
                "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
                "ط¹ط±ط¨غŒ طھط®طµطµغŒ",
                "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
                "ط±غŒط§ط¶غŒ ظˆ ط¢ظ…ط§ط±",
                "ط¹ظ„ظˆظ… ظˆ ظپظ†ظˆظ† ط§ط¯ط¨غŒ",
                "ط¬ط§ظ…ط¹ظ‡â€Œط´ظ†ط§ط³غŒ",
                "ظپظ„ط³ظپظ‡",
                "طھط§ط±غŒط®",
                "ط¬ط؛ط±ط§ظپغŒط§",
                "ط³ظ„ط§ظ…طھ ظˆ ط¨ظ‡ط¯ط§ط´طھ",
            ],
        },
    },
    "ط´ط§ط®ظ‡ ظپظ†غŒâ€Œظˆط­ط±ظپظ‡â€Œط§غŒ": {
        "ظ¾ط§غŒظ‡ ط¯ظ‡ظ…": [
            "ظپط§ط±ط³غŒ ظˆ ظ†ع¯ط§ط±ط´",
            "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
            "ط¹ط±ط¨غŒطŒ ط²ط¨ط§ظ† ظ‚ط±ط¢ظ†",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ط±غŒط§ط¶غŒ",
            "ط§ظ„ط²ط§ظ…ط§طھ ظ…ط­غŒط· ع©ط§ط±",
            "ط¬ط؛ط±ط§ظپغŒط§غŒ ط§غŒط±ط§ظ†",
        ],
        "ظ¾ط§غŒظ‡ غŒط§ط²ط¯ظ‡ظ…": [
            "ظپط§ط±ط³غŒ ظˆ ظ†ع¯ط§ط±ط´",
            "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
            "ط¹ط±ط¨غŒطŒ ط²ط¨ط§ظ† ظ‚ط±ط¢ظ†",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ط±غŒط§ط¶غŒ",
            "طھط§ط±غŒط® ظ…ط¹ط§طµط± ط§غŒط±ط§ظ†",
            "ط§ظ†ط³ط§ظ† ظˆ ظ…ط­غŒط· ط²غŒط³طھ",
            "ع©ط§ط±ع¯ط§ظ‡ ظ†ظˆط¢ظˆط±غŒ ظˆ ع©ط§ط±ط¢ظپط±غŒظ†غŒ",
            "طھظپع©ط± ظˆ ط³ظˆط§ط¯ ط±ط³ط§ظ†ظ‡â€Œط§غŒ",
        ],
        "ظ¾ط§غŒظ‡ ط¯ظˆط§ط²ط¯ظ‡ظ…": [
            "ظپط§ط±ط³غŒ ظˆ ظ†ع¯ط§ط±ط´",
            "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
            "ط¹ط±ط¨غŒطŒ ط²ط¨ط§ظ† ظ‚ط±ط¢ظ†",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ط³ظ„ط§ظ…طھ ظˆ ط¨ظ‡ط¯ط§ط´طھ",
            "ظ‡ظˆغŒطھ ط§ط¬طھظ…ط§ط¹غŒ",
            "ط§ط®ظ„ط§ظ‚ ط­ط±ظپظ‡â€Œط§غŒ",
            "ط¢ظ…ط§ط¯ع¯غŒ ط¯ظپط§ط¹غŒ",
            "ظ…ط¯غŒط±غŒطھ ط®ط§ظ†ظˆط§ط¯ظ‡ ظˆ ط³ط¨ع© ط²ظ†ط¯ع¯غŒ",
        ],
    },
    "ط´ط§ط®ظ‡ ع©ط§ط±ط¯ط§ظ†ط´": {
        "ظ¾ط§غŒظ‡ ط¯ظ‡ظ…": [
            "ظپط§ط±ط³غŒ ظˆ ظ†ع¯ط§ط±ط´",
            "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
            "ط¹ط±ط¨غŒطŒ ط²ط¨ط§ظ† ظ‚ط±ط¢ظ†",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ط±غŒط§ط¶غŒ",
            "ط¬ط؛ط±ط§ظپغŒط§غŒ ط§غŒط±ط§ظ†",
            "ط§ظ„ط²ط§ظ…ط§طھ ظ…ط­غŒط· ع©ط§ط±",
        ],
        "ظ¾ط§غŒظ‡ غŒط§ط²ط¯ظ‡ظ…": [
            "ظپط§ط±ط³غŒ ظˆ ظ†ع¯ط§ط±ط´",
            "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
            "ط¹ط±ط¨غŒطŒ ط²ط¨ط§ظ† ظ‚ط±ط¢ظ†",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ط±غŒط§ط¶غŒ",
            "طھط§ط±غŒط® ظ…ط¹ط§طµط± ط§غŒط±ط§ظ†",
            "ط§ظ†ط³ط§ظ† ظˆ ظ…ط­غŒط· ط²غŒط³طھ",
            "ع©ط§ط±ع¯ط§ظ‡ ظ†ظˆط¢ظˆط±غŒ ظˆ ع©ط§ط±ط¢ظپط±غŒظ†غŒ",
            "طھظپع©ط± ظˆ ط³ظˆط§ط¯ ط±ط³ط§ظ†ظ‡â€Œط§غŒ",
        ],
        "ظ¾ط§غŒظ‡ ط¯ظˆط§ط²ط¯ظ‡ظ…": [
            "ظپط§ط±ط³غŒ ظˆ ظ†ع¯ط§ط±ط´",
            "ط¯غŒظ† ظˆ ط²ظ†ط¯ع¯غŒ",
            "ط¹ط±ط¨غŒطŒ ط²ط¨ط§ظ† ظ‚ط±ط¢ظ†",
            "ط²ط¨ط§ظ† ط§ظ†ع¯ظ„غŒط³غŒ",
            "ط³ظ„ط§ظ…طھ ظˆ ط¨ظ‡ط¯ط§ط´طھ",
            "ظ‡ظˆغŒطھ ط§ط¬طھظ…ط§ط¹غŒ",
            "ط§ط®ظ„ط§ظ‚ ط­ط±ظپظ‡â€Œط§غŒ",
            "ظ…ط¯غŒط±غŒطھ ط®ط§ظ†ظˆط§ط¯ظ‡ ظˆ ط³ط¨ع© ط²ظ†ط¯ع¯غŒ",
        ],
    },
}
def get_textbooks_list(stage=None, grade=None, field=None):
    if not stage or stage not in SCHOOL_TEXTBOOKS:
        return []
    stage_data = SCHOOL_TEXTBOOKS[stage]
    if not grade or grade not in stage_data:
        return []
    grade_data = stage_data[grade]
    if isinstance(grade_data, list):
        return grade_data
    if isinstance(grade_data, dict):
        if field and field in grade_data:
            return grade_data[field]
        all_books = []
        for books in grade_data.values():
            for b in books:
                if b not in all_books:
                    all_books.append(b)
        return all_books
    return []
init_db()


def _norm_emoji(val):
    if not val:
        return ''
    s = unicodedata.normalize('NFC', str(val).strip())
    return s.replace('\uFE0F', '')


ALLOWED_STICKER_SET = {_norm_emoji(st): st for st in GROUP_STICKERS}


def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash("ظ„ط·ظپط§ظ‹ ط§ط¨طھط¯ط§ ظˆط§ط±ط¯ ط­ط³ط§ط¨ ع©ط§ط±ط¨ط±غŒ ط®ظˆط¯ ط´ظˆغŒط¯.", "warning")
                return redirect(url_for('auth'))
            user_role = session.get('role')
            if role:
                if isinstance(role, (list, tuple, set)):
                    if user_role not in role:
                        flash("ط´ظ…ط§ ظ…ط¬ظˆط² ط¯ط³طھط±ط³غŒ ط¨ظ‡ ط§غŒظ† ط¨ط®ط´ ط±ط§ ظ†ط¯ط§ط±غŒط¯.", "danger")
                        return redirect(url_for('index'))
                elif user_role != role:
                    flash("ط´ظ…ط§ ظ…ط¬ظˆط² ط¯ط³طھط±ط³غŒ ط¨ظ‡ ط§غŒظ† ط¨ط®ط´ ط±ط§ ظ†ط¯ط§ط±غŒط¯.", "danger")
                    return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def _safe_int(val, default=0):
    if val is None:
        return default
    s = str(val).strip()
    if not s:
        return default
    try:
        return int(float(s))
    except (ValueError, TypeError):
        return default


def _safe_float(val, default=1.0, min_val=0.0, max_val=100.0):
    if val is None:
        return default
    s = str(val).strip()
    if not s:
        return default
    try:
        num = float(s)
    except (ValueError, TypeError):
        return default
    return max(min_val, min(num, max_val))


def _normalize_option(val):
    s = (str(val) if val is not None else '').strip().upper()
    mapping = {'1': 'A', '2': 'B', '3': 'C', '4': 'D'}
    return mapping.get(s, s)


def _generate_invite_code():
    return secrets.token_urlsafe(6).replace('-', '').replace('_', '').upper()[:10]


def _extract_invite_code(raw_val):
    cleaned = (raw_val or '').strip().rstrip('/')
    if not cleaned:
        return ''
    tail = cleaned.split('/')[-1].split('?')[0].split('#')[0].strip()
    return tail.upper()


def _ensure_users_schema(conn):
    cols_info = conn.execute("PRAGMA table_info(users)").fetchall()
    if not cols_info:
        return
    col_names = {row['name'] for row in cols_info}
    if 'school_name' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN school_name TEXT DEFAULT ''")
    if 'specialty' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN specialty TEXT DEFAULT ''")
    if 'grade_id' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN grade_id INTEGER DEFAULT 8")
    conn.commit()


def _ensure_exams_and_questions_schema(conn):
    exam_cols_info = conn.execute("PRAGMA table_info(exams)").fetchall()
    if exam_cols_info:
        exam_cols = {row['name'] for row in exam_cols_info}
        if 'creator_id' not in exam_cols:
            conn.execute("ALTER TABLE exams ADD COLUMN creator_id INTEGER")
            if 'teacher_id' in exam_cols:
                conn.execute("UPDATE exams SET creator_id = teacher_id WHERE creator_id IS NULL")
        if 'is_published' not in exam_cols:
            conn.execute("ALTER TABLE exams ADD COLUMN is_published INTEGER DEFAULT 1")

    q_cols_info = conn.execute("PRAGMA table_info(questions)").fetchall()
    if q_cols_info:
        q_cols = {row['name'] for row in q_cols_info}
        if 'points' not in q_cols:
            conn.execute("ALTER TABLE questions ADD COLUMN points REAL DEFAULT 1.0")
            conn.execute("UPDATE questions SET points = 1.0 WHERE points IS NULL OR points <= 0")

    conn.execute('''
        CREATE TABLE IF NOT EXISTS teacher_student_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            manual_score REAL NOT NULL,
            feedback TEXT DEFAULT '',
            scored_at TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(exam_id, student_id)
        )
    ''')
    tss_cols = {row['name'] for row in conn.execute("PRAGMA table_info(teacher_student_scores)").fetchall()}
    if 'scored_at' not in tss_cols:
        conn.execute("ALTER TABLE teacher_student_scores ADD COLUMN scored_at TEXT DEFAULT ''")
    conn.commit()


def _ensure_group_tables(conn):
    _ensure_users_schema(conn)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            class_id INTEGER,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            invite_code TEXT DEFAULT '',
            allow_text INTEGER DEFAULT 1,
            allow_image INTEGER DEFAULT 1,
            allow_audio INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS study_group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id, user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            msg_type TEXT NOT NULL DEFAULT 'text',
            content TEXT DEFAULT '',
            media_path TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    grp_cols = [row['name'] for row in conn.execute("PRAGMA table_info(study_groups)").fetchall()]
    if 'invite_code' not in grp_cols:
        conn.execute("ALTER TABLE study_groups ADD COLUMN invite_code TEXT DEFAULT ''")

    mem_cols = [row['name'] for row in conn.execute("PRAGMA table_info(study_group_members)").fetchall()]
    if 'role' not in mem_cols:
        conn.execute("ALTER TABLE study_group_members ADD COLUMN role TEXT NOT NULL DEFAULT 'member'")

    groups_without_code = conn.execute(
        "SELECT id, teacher_id FROM study_groups WHERE invite_code IS NULL OR TRIM(invite_code) = ''"
    ).fetchall()
    for g in groups_without_code:
        code = _generate_invite_code()
        conn.execute("UPDATE study_groups SET invite_code = ? WHERE id = ?", (code, g['id']))
        conn.execute(
            "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'admin')",
            (g['id'], g['teacher_id'])
        )

    conn.commit()


def _ensure_assignment_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            creator_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            duration_hours INTEGER NOT NULL DEFAULT 24,
            due_at TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_assignment_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            note TEXT DEFAULT '',
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(assignment_id, user_id)
        )
    ''')
    conn.commit()


def _ensure_attendance_and_dm_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            recorded_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id, attendance_date)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_attendance_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attendance_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'present',
            UNIQUE(attendance_id, user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS teacher_private_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            group_id INTEGER,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


def _ensure_school_management_tables(conn):
    _ensure_users_schema(conn)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_class_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL UNIQUE,
            start_time TEXT NOT NULL DEFAULT '08:00',
            days_of_week TEXT NOT NULL DEFAULT '0,1,2,3,4,5,6',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS school_deputies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            principal_id INTEGER NOT NULL,
            deputy_user_id INTEGER NOT NULL,
            deputy_title TEXT NOT NULL DEFAULT 'ظ…ط¹ط§ظˆظ† ط¢ظ…ظˆط²ط´غŒ',
            school_name TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(principal_id, deputy_user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS school_class_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_by INTEGER NOT NULL,
            class_id INTEGER,
            group_id INTEGER,
            day_name TEXT NOT NULL,
            session_date TEXT NOT NULL,
            class_name TEXT NOT NULL,
            start_time TEXT NOT NULL,
            instructor_name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


def _ensure_poll_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_polls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            creator_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            explanation TEXT DEFAULT '',
            correct_index INTEGER NOT NULL,
            reveal_answer INTEGER DEFAULT 0,
            is_open INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_poll_options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            option_index INTEGER NOT NULL,
            option_text TEXT NOT NULL,
            UNIQUE(poll_id, option_index)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_poll_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            option_index INTEGER NOT NULL,
            voted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(poll_id, user_id)
        )
    ''')
    conn.commit()


def _ensure_notification_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS student_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            notif_type TEXT NOT NULL DEFAULT 'alarm',
            category TEXT NOT NULL DEFAULT 'ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±',
            title TEXT NOT NULL,
            detail TEXT DEFAULT '',
            group_id INTEGER,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


def _create_alarm_notification(conn, student_id, notif_type, category, title, detail='', group_id=None):
    _ensure_notification_tables(conn)
    if not student_id or not title:
        return
    bell_cat = category if "\U0001F514" in (category or "") else f"\U0001F514 {category or 'ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±'}"
    conn.execute('''
        INSERT INTO student_notifications (student_id, notif_type, category, title, detail, group_id, is_read)
        VALUES (?, ?, ?, ?, ?, ?, 0)
    ''', (student_id, notif_type or 'alarm', bell_cat, title, detail, group_id))


def _notify_group_students(conn, group, notif_type, category, title, detail='', exclude_user_id=None):
    _ensure_group_tables(conn)
    _ensure_notification_tables(conn)
    student_ids = set()

    mem_rows = conn.execute('''
        SELECT sgm.user_id
        FROM study_group_members sgm
        JOIN users u ON sgm.user_id = u.id
        WHERE sgm.group_id = ? AND u.role = 'student'
    ''', (group['id'],)).fetchall()
    for r in mem_rows:
        student_ids.add(r['user_id'])

    if group['class_id']:
        cls_rows = conn.execute('''
            SELECT cm.student_id
            FROM class_members cm
            JOIN users u ON cm.student_id = u.id
            WHERE cm.class_id = ? AND u.role = 'student'
        ''', (group['class_id'],)).fetchall()
        for r in cls_rows:
            student_ids.add(r['student_id'])

    for sid in student_ids:
        if exclude_user_id and sid == exclude_user_id:
            continue
        _create_alarm_notification(conn, sid, notif_type, category, title, detail, group_id=group['id'])


def _parse_hhmm_to_today(hhmm_str, base_now):
    try:
        parts = (hhmm_str or "08:00").strip().split(":")
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        return base_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    except Exception:
        return None


def _get_student_alerts(conn, user_id):
    _ensure_assignment_tables(conn)
    _ensure_group_tables(conn)
    _ensure_school_management_tables(conn)
    _ensure_notification_tables(conn)

    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    today_weekday = str(now.weekday())
    today_fa_day = PERSIAN_WEEKDAYS.get(now.weekday(), '')

    alerts = []

    saved_notifs = conn.execute('''
        SELECT id, notif_type, category, title, detail, group_id, is_read, created_at
        FROM student_notifications
        WHERE student_id = ?
        ORDER BY is_read ASC, id DESC LIMIT 25
    ''', (user_id,)).fetchall()

    for n in saved_notifs:
        cat = n['category'] or "ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±"
        if "\U0001F514" not in cat:
            cat = f"\U0001F514 {cat}"
        alerts.append({
            "id": n['id'],
            "type": n['notif_type'] or "alarm",
            "category": cat,
            "title": n['title'],
            "detail": n['detail'] or (n['created_at'][:16] if n['created_at'] else ""),
            "group_id": n['group_id'],
            "is_read": bool(n['is_read']),
            "play_bell": not bool(n['is_read'])
        })

    assignments = conn.execute('''
        SELECT ga.id, ga.title, ga.due_at, sg.id as group_id, sg.name as group_name,
               CASE WHEN gas.id IS NOT NULL THEN 1 ELSE 0 END as is_submitted
        FROM group_assignments ga
        JOIN study_groups sg ON ga.group_id = sg.id
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN group_assignment_submissions gas ON gas.assignment_id = ga.id AND gas.user_id = ?
        WHERE (sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL)
          AND (date(ga.created_at) = ? OR date(ga.due_at) >= ?)
        ORDER BY ga.due_at ASC
    ''', (user_id, user_id, user_id, today_str, today_str)).fetchall()

    for asn in assignments:
        if asn['is_submitted']:
            continue
        try:
            due_dt = datetime.strptime(asn['due_at'], "%Y-%m-%d %H:%M:%S")
        except Exception:
            continue

        rem_seconds = int((due_dt - now).total_seconds())
        if rem_seconds <= 0:
            alerts.append({
                "type": "danger",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± ظ¾ط§غŒط§ظ† ظ…ظ‡ظ„طھ طھع©ظ„غŒظپ",
                "title": f"ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¯ط± ع¯ط±ظˆظ‡ آ«{asn['group_name']}آ» ط¨ظ‡ ظ¾ط§غŒط§ظ† ط±ط³غŒط¯ظ‡ ط§ط³طھ.",
                "detail": "ط¯ط± طµظˆط±طھ ظ†غŒط§ط² ظˆط¶ط¹غŒطھ طھط­ظˆغŒظ„ ط±ط§ ط¨ط±ط±ط³غŒ ع©ظ†غŒط¯.",
                "group_id": asn['group_id'],
                "play_bell": True
            })
        elif 0 < rem_seconds <= 1800:
            mins = max(1, (rem_seconds + 59) // 60)
            alerts.append({
                "type": "danger",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ظ¾ط§غŒط§ظ†غŒ طھع©ظ„غŒظپ",
                "title": f"طھظ†ظ‡ط§ {mins} ط¯ظ‚غŒظ‚ظ‡ (ع©ظ…طھط± ط§ط² غ³غ° ط¯ظ‚غŒظ‚ظ‡) طھط§ ظ¾ط§غŒط§ظ† ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¨ط§ظ‚غŒ ظ…ط§ظ†ط¯ظ‡ ط§ط³طھ!",
                "detail": f"ع¯ط±ظˆظ‡: {asn['group_name']} | ظ…ظ‡ظ„طھ: {asn['due_at'][:16]}",
                "group_id": asn['group_id'],
                "play_bell": True
            })

    sessions = conn.execute('''
        SELECT DISTINCT scs.id, scs.day_name, scs.session_date, scs.class_name,
               scs.start_time, scs.instructor_name, scs.group_id
        FROM school_class_sessions scs
        LEFT JOIN class_members cm ON scs.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN study_group_members sgm ON scs.group_id = sgm.group_id AND sgm.user_id = ?
        WHERE (cm.student_id IS NOT NULL OR sgm.user_id IS NOT NULL OR scs.class_id IS NULL)
    ''', (user_id, user_id)).fetchall()

    matched_session_groups = set()
    for scs in sessions:
        if scs['day_name'] and today_fa_day and scs['day_name'].strip() != today_fa_day:
            continue
        start_dt = _parse_hhmm_to_today(scs['start_time'], now)
        if not start_dt:
            continue
        diff_seconds = int((start_dt - now).total_seconds())
        summary_line = f"{scs['day_name']} - {scs['session_date']} - {scs['class_name']} - ط³ط§ط¹طھ {scs['start_time']} - {scs['instructor_name']}"
        if 0 < diff_seconds <= 1800:
            mins_to_start = max(1, (diff_seconds + 59) // 60)
            alerts.append({
                "type": "warning",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ط´ط±ظˆط¹ ع©ظ„ط§ط³",
                "title": f"طھط§ ط´ط±ظˆط¹ ع©ظ„ط§ط³ آ«{scs['class_name']}آ» ({scs['instructor_name']}) ظپظ‚ط· {mins_to_start} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒ ظ…ط§ظ†ط¯ظ‡ ط§ط³طھ.",
                "detail": summary_line,
                "group_id": scs['group_id'],
                "play_bell": True
            })
            if scs['group_id']:
                matched_session_groups.add(scs['group_id'])
        elif -1800 <= diff_seconds <= 0:
            alerts.append({
                "type": "info",
                "category": "\U0001F514 ط²ظ†ع¯ ط²ظ…ط§ظ† ط­ط¶ظˆط± ط¯ط± ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{scs['class_name']}آ» ط¨ط§ ط­ط¶ظˆط± {scs['instructor_name']} ط¯ط± ط­ط§ظ„ ط¨ط±ع¯ط²ط§ط±غŒ ط§ط³طھ.",
                "detail": summary_line,
                "group_id": scs['group_id'],
                "play_bell": False
            })
            if scs['group_id']:
                matched_session_groups.add(scs['group_id'])

    groups_with_schedule = conn.execute('''
        SELECT DISTINCT sg.id, sg.name,
               COALESCE(gcs.start_time, '08:00') as start_time,
               COALESCE(gcs.days_of_week, '0,1,2,3,4,5,6') as days_of_week
        FROM study_groups sg
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN group_class_schedules gcs ON gcs.group_id = sg.id
        WHERE (sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL)
    ''', (user_id, user_id)).fetchall()

    for grp in groups_with_schedule:
        if grp['id'] in matched_session_groups:
            continue
        active_days = [d.strip() for d in (grp['days_of_week'] or '').split(',') if d.strip()]
        if active_days and today_weekday not in active_days:
            continue

        start_dt = _parse_hhmm_to_today(grp['start_time'], now)
        if not start_dt:
            continue

        diff_seconds = int((start_dt - now).total_seconds())
        if 0 < diff_seconds <= 1800:
            mins_to_start = max(1, (diff_seconds + 59) // 60)
            alerts.append({
                "type": "warning",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ط´ط±ظˆط¹ ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{grp['name']}آ» طھط§ {mins_to_start} ط¯ظ‚غŒظ‚ظ‡ ط¯غŒع¯ط± (ط³ط§ط¹طھ {grp['start_time']}) ط´ط±ظˆط¹ ظ…غŒâ€Œط´ظˆط¯.",
                "detail": "ط¨ط±ط§غŒ ط­ط¶ظˆط± ط¨ظ‡â€Œظ…ظˆظ‚ط¹ ط¯ط± ع©ظ„ط§ط³ ط¢ظ…ط§ط¯ظ‡ ط´ظˆغŒط¯.",
                "group_id": grp['id'],
                "play_bell": True
            })
        elif -1800 <= diff_seconds <= 0:
            alerts.append({
                "type": "info",
                "category": "\U0001F514 ط²ظ†ع¯ ط²ظ…ط§ظ† ط­ط¶ظˆط± ط¯ط± ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{grp['name']}آ» ط§ط² ط³ط§ط¹طھ {grp['start_time']} ط¢ط؛ط§ط² ط´ط¯ظ‡ ط§ط³طھ.",
                "detail": "ط¨ط±ط§غŒ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ ظˆ ظپط¹ط§ظ„غŒطھ ع©ظ„ط§ط³غŒ ظˆط§ط±ط¯ ع¯ط±ظˆظ‡ ط´ظˆغŒط¯.",
                "group_id": grp['id'],
                "play_bell": False
            })

    return alerts


def _format_remaining_time(due_at_str):
    try:
        due_dt = datetime.strptime(due_at_str, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return {"text": "ظ†ط§ظ…ط´ط®طµ", "expired": False, "urgent": False}

    now = datetime.now()
    diff = due_dt - now
    total_seconds = int(diff.total_seconds())

    if total_seconds <= 0:
        return {"text": "ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ ط¨ظ‡ ظ¾ط§غŒط§ظ† ط±ط³غŒط¯ظ‡ ط§ط³طھ", "expired": True, "urgent": False}

    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60

    if hours >= 24:
        days = hours // 24
        rem_h = hours % 24
        text = f"{days} ط±ظˆط² ظˆ {rem_h} ط³ط§ط¹طھ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"
    elif hours > 0:
        text = f"{hours} ط³ط§ط¹طھ ظˆ {minutes} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"
    else:
        text = f"{minutes} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"

    return {
        "text": text,
        "expired": False,
        "urgent": total_seconds <= 1800
    }


def _get_group_assignments_data(conn, group_id, user_id):
    _ensure_assignment_tables(conn)
    today_str = datetime.now().strftime("%Y-%m-%d")

    rows = conn.execute('''
        SELECT ga.*, u.display_name as creator_name,
               (SELECT COUNT(*) FROM group_assignment_submissions gas WHERE gas.assignment_id = ga.id) as submission_count
        FROM group_assignments ga
        JOIN users u ON ga.creator_id = u.id
        WHERE ga.group_id = ?
          AND (date(ga.created_at) = ? OR date(ga.due_at) >= ?)
        ORDER BY ga.due_at ASC, ga.id DESC
    ''', (group_id, today_str, today_str)).fetchall()

    my_subs = conn.execute('''
        SELECT assignment_id, note, submitted_at
        FROM group_assignment_submissions
        WHERE user_id = ?
    ''', (user_id,)).fetchall()
    sub_map = {r['assignment_id']: dict(r) for r in my_subs}

    result = []
    for r in rows:
        item = dict(r)
        rem = _format_remaining_time(r['due_at'])
        item['remaining_text'] = rem['text']
        item['is_expired'] = rem['expired']
        item['is_urgent'] = rem['urgent']
        item['is_submitted'] = r['id'] in sub_map
        item['my_submission'] = sub_map.get(r['id'])
        result.append(item)

    return result


def _get_group_polls_data(conn, group_id, user_id, is_staff):
    _ensure_poll_tables(conn)
    polls = conn.execute('''
        SELECT gp.*, u.display_name as creator_name
        FROM group_polls gp
        JOIN users u ON gp.creator_id = u.id
        WHERE gp.group_id = ?
        ORDER BY gp.id DESC
    ''', (group_id,)).fetchall()

    result = []
    for p in polls:
        options = conn.execute('''
            SELECT option_index, option_text
            FROM group_poll_options
            WHERE poll_id = ?
            ORDER BY option_index ASC
        ''', (p['id'],)).fetchall()

        votes = conn.execute('''
            SELECT gpv.user_id, gpv.option_index, u.display_name
            FROM group_poll_votes gpv
            JOIN users u ON gpv.user_id = u.id
            WHERE gpv.poll_id = ?
            ORDER BY gpv.voted_at ASC
        ''', (p['id'],)).fetchall()

        total_votes = len(votes)
        counts_by_idx = {}
        voters_by_idx = {}
        my_vote_idx = None

        for v in votes:
            idx = v['option_index']
            counts_by_idx[idx] = counts_by_idx.get(idx, 0) + 1
            voters_by_idx.setdefault(idx, []).append(v['display_name'])
            if v['user_id'] == user_id:
                my_vote_idx = idx

        can_see_correct = bool(is_staff or p['reveal_answer'] or (my_vote_idx is not None))

        opt_list = []
        for opt in options:
            idx = opt['option_index']
            cnt = counts_by_idx.get(idx, 0)
            pct = round((cnt / total_votes) * 100, 1) if total_votes > 0 else 0
            opt_list.append({
                'option_index': idx,
                'option_text': opt['option_text'],
                'vote_count': cnt,
                'percent': pct,
                'is_my_choice': (my_vote_idx == idx),
                'is_correct': (idx == p['correct_index']) if can_see_correct else False,
                'voters': voters_by_idx.get(idx, []) if is_staff else []
            })

        item = dict(p)
        item['options'] = opt_list
        item['total_votes'] = total_votes
        item['my_vote_idx'] = my_vote_idx
        item['can_see_correct'] = can_see_correct
        item['is_my_vote_correct'] = (my_vote_idx == p['correct_index']) if my_vote_idx is not None else None
        result.append(item)

    return result


def _build_daily_report_text(conn, group, today_str):
    _ensure_attendance_and_dm_tables(conn)
    _ensure_assignment_tables(conn)

    att_row = conn.execute(
        "SELECT id FROM group_attendance WHERE group_id = ? AND attendance_date = ?",
        (group['id'], today_str)
    ).fetchone()

    absent_names = []
    late_names = []
    if att_row:
        absent_rows = conn.execute('''
            SELECT u.display_name, gar.status
            FROM group_attendance_records gar
            JOIN users u ON gar.user_id = u.id
            WHERE gar.attendance_id = ? AND gar.status IN ('absent', 'late')
            ORDER BY u.display_name ASC
        ''', (att_row['id'],)).fetchall()
        for r in absent_rows:
            if r['status'] == 'absent':
                absent_names.append(r['display_name'])
            elif r['status'] == 'late':
                late_names.append(r['display_name'])

    sub_rows = conn.execute('''
        SELECT DISTINCT u.display_name, ga.title as assignment_title
        FROM group_assignment_submissions gas
        JOIN group_assignments ga ON gas.assignment_id = ga.id
        JOIN users u ON gas.user_id = u.id
        WHERE ga.group_id = ?
          AND (date(ga.created_at) = ? OR date(gas.submitted_at) = ?)
        ORDER BY u.display_name ASC
    ''', (group['id'], today_str, today_str)).fetchall()

    lines = [
        f"ع¯ط²ط§ط±ط´ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ ظˆ طھع©ط§ظ„غŒظپ ع¯ط±ظˆظ‡ آ«{group['name']}آ» â€” طھط§ط±غŒط®: {today_str}",
        "",
        "ط؛ط§غŒط¨غŒظ† ط§ظ…ط±ظˆط²:"
    ]
    if absent_names:
        for name in absent_names:
            lines.append(f"- {name}")
    else:
        lines.append("- ظ…ظˆط±ط¯غŒ ط«ط¨طھ ظ†ط´ط¯ظ‡ ط§ط³طھ")

    if late_names:
        lines.append("")
        lines.append("طھط£ط®غŒط± ط§ظ…ط±ظˆط²:")
        for name in late_names:
            lines.append(f"- {name}")

    lines.append("")
    lines.append("ط§ط±ط³ط§ظ„â€Œع©ظ†ظ†ط¯ع¯ط§ظ† طھع©ط§ظ„غŒظپ ط§ظ…ط±ظˆط²:")
    submitter_names = []
    if sub_rows:
        seen = set()
        for r in sub_rows:
            if r['display_name'] not in submitter_names:
                submitter_names.append(r['display_name'])
            entry = f"{r['display_name']} ({r['assignment_title']})"
            if entry not in seen:
                seen.add(entry)
                lines.append(f"- {entry}")
    else:
        lines.append("- ظ‡ظ†ظˆط² طھع©ظ„غŒظپغŒ طھط­ظˆغŒظ„ ط¯ط§ط¯ظ‡ ظ†ط´ط¯ظ‡ ط§ط³طھ")

    return "\n".join(lines), absent_names, submitter_names


def _send_report_to_teacher_pv(conn, group, sender_id, today_str):
    report_text, _, _ = _build_daily_report_text(conn, group, today_str)
    teacher_id = group['teacher_id']

    conn.execute('''
        INSERT INTO teacher_private_messages (teacher_id, sender_id, group_id, content)
        VALUES (?, ?, ?, ?)
    ''', (teacher_id, sender_id, group['id'], report_text))

    conn.execute('''
        INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
        VALUES (?, ?, 'text', ?, '')
    ''', (group['id'], sender_id, f"[ط§ط±ط³ط§ظ„ ط¨ظ‡ ظ¾غŒâ€ŒظˆغŒ ظ…ط¹ظ„ظ…]\n{report_text}"))
    conn.commit()
    return report_text


def _get_user_group_role(conn, group, user_id, system_role):
    if system_role in ('teacher', 'principal', 'deputy') and group['teacher_id'] == user_id:
        return 'admin'
    row = conn.execute(
        "SELECT role FROM study_group_members WHERE group_id = ? AND user_id = ?",
        (group['id'], user_id)
    ).fetchone()
    if row and row['role'] in GROUP_ROLES:
        return row['role']
    if system_role == 'principal':
        return 'admin'
    if system_role == 'deputy':
        return 'deputy'
    return None


def _is_school_admin_or_deputy(conn, user_id, system_role):
    if system_role in ('principal', 'deputy', 'teacher', 'admin'):
        return True
    _ensure_school_management_tables(conn)
    dep = conn.execute(
        "SELECT 1 FROM school_deputies WHERE deputy_user_id = ?",
        (user_id,)
    ).fetchone()
    return dep is not None


def _add_student_to_class_and_groups(conn, student_id, class_id=None, group_id=None):
    _ensure_group_tables(conn)
    if class_id:
        conn.execute(
            "INSERT OR IGNORE INTO class_members (class_id, student_id) VALUES (?, ?)",
            (class_id, student_id)
        )
        linked_groups = conn.execute(
            "SELECT id FROM study_groups WHERE class_id = ?",
            (class_id,)
        ).fetchall()
        for lg in linked_groups:
            conn.execute(
                "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
                (lg['id'], student_id)
            )
    if group_id:
        conn.execute(
            "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
            (group_id, student_id)
        )


def _allowed_file(filename, allowed_set):
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].strip().lower()
    return ext in allowed_set


from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime, timedelta
import os
import secrets
import unicodedata
from database import init_db, get_db, generate_class_code

app = Flask(__name__)
app.secret_key = os.environ.get("RASA_SECRET_KEY", "rasa-stable-session-key-2026")

ALLOWED_IMAGE_EXTS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_AUDIO_EXTS = {'mp3', 'wav', 'ogg', 'm4a', 'webm'}

GROUP_STICKERS = [
    '\U0001F44D',  # ًں‘چ
    '\U0001F44F',  # ًں‘ڈ
    '\U0001F389',  # ًںژ‰
    '\U0001F4A1',  # ًں’،
    '\u2753',      # â‌“
    '\u2705',      # âœ…
    '\U0001F525',  # ًں”¥
    '\u2764\uFE0F',# â‌¤ï¸ڈ
    '\U0001F64F',  # ًں™ڈ
    '\U0001F3AF',  # ًںژ¯
]

GROUP_ROLES = {
    'member': 'ط¹ط¶ظˆ',
    'secretary': 'ط¯ط¨غŒط±',
    'deputy': 'ظ…ط¹ط§ظˆظ†',
    'admin': 'ظ…ط¯غŒط±',
}
GROUP_STAFF_ROLES = {'admin', 'deputy', 'secretary'}
GROUP_MANAGER_ROLES = {'admin', 'deputy'}

PERSIAN_WEEKDAYS = {
    0: 'ط¯ظˆط´ظ†ط¨ظ‡',
    1: 'ط³ظ‡â€Œط´ظ†ط¨ظ‡',
    2: 'ع†ظ‡ط§ط±ط´ظ†ط¨ظ‡',
    3: 'ظ¾ظ†ط¬â€Œط´ظ†ط¨ظ‡',
    4: 'ط¬ظ…ط¹ظ‡',
    5: 'ط´ظ†ط¨ظ‡',
    6: 'غŒع©â€Œط´ظ†ط¨ظ‡',
}

init_db()


def _norm_emoji(val):
    if not val:
        return ''
    s = unicodedata.normalize('NFC', str(val).strip())
    return s.replace('\uFE0F', '')


ALLOWED_STICKER_SET = {_norm_emoji(st): st for st in GROUP_STICKERS}


def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash("ظ„ط·ظپط§ظ‹ ط§ط¨طھط¯ط§ ظˆط§ط±ط¯ ط­ط³ط§ط¨ ع©ط§ط±ط¨ط±غŒ ط®ظˆط¯ ط´ظˆغŒط¯.", "warning")
                return redirect(url_for('auth'))
            user_role = session.get('role')
            if role:
                if isinstance(role, (list, tuple, set)):
                    if user_role not in role:
                        flash("ط´ظ…ط§ ظ…ط¬ظˆط² ط¯ط³طھط±ط³غŒ ط¨ظ‡ ط§غŒظ† ط¨ط®ط´ ط±ط§ ظ†ط¯ط§ط±غŒط¯.", "danger")
                        return redirect(url_for('index'))
                elif user_role != role:
                    flash("ط´ظ…ط§ ظ…ط¬ظˆط² ط¯ط³طھط±ط³غŒ ط¨ظ‡ ط§غŒظ† ط¨ط®ط´ ط±ط§ ظ†ط¯ط§ط±غŒط¯.", "danger")
                    return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def _safe_int(val, default=0):
    if val is None:
        return default
    s = str(val).strip()
    if not s:
        return default
    try:
        return int(float(s))
    except (ValueError, TypeError):
        return default


def _safe_float(val, default=1.0, min_val=0.0, max_val=100.0):
    if val is None:
        return default
    s = str(val).strip()
    if not s:
        return default
    try:
        num = float(s)
    except (ValueError, TypeError):
        return default
    return max(min_val, min(num, max_val))


def _normalize_option(val):
    s = (str(val) if val is not None else '').strip().upper()
    mapping = {'1': 'A', '2': 'B', '3': 'C', '4': 'D'}
    return mapping.get(s, s)


def _generate_invite_code():
    return secrets.token_urlsafe(6).replace('-', '').replace('_', '').upper()[:10]


def _extract_invite_code(raw_val):
    cleaned = (raw_val or '').strip().rstrip('/')
    if not cleaned:
        return ''
    tail = cleaned.split('/')[-1].split('?')[0].split('#')[0].strip()
    return tail.upper()


def _ensure_users_schema(conn):
    cols_info = conn.execute("PRAGMA table_info(users)").fetchall()
    if not cols_info:
        return
    col_names = {row['name'] for row in cols_info}
    if 'school_name' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN school_name TEXT DEFAULT ''")
    if 'specialty' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN specialty TEXT DEFAULT ''")
    if 'grade_id' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN grade_id INTEGER DEFAULT 8")
    conn.commit()


def _ensure_exams_and_questions_schema(conn):
    exam_cols_info = conn.execute("PRAGMA table_info(exams)").fetchall()
    if exam_cols_info:
        exam_cols = {row['name'] for row in exam_cols_info}
        if 'creator_id' not in exam_cols:
            conn.execute("ALTER TABLE exams ADD COLUMN creator_id INTEGER")
            if 'teacher_id' in exam_cols:
                conn.execute("UPDATE exams SET creator_id = teacher_id WHERE creator_id IS NULL")
        if 'is_published' not in exam_cols:
            conn.execute("ALTER TABLE exams ADD COLUMN is_published INTEGER DEFAULT 1")

    q_cols_info = conn.execute("PRAGMA table_info(questions)").fetchall()
    if q_cols_info:
        q_cols = {row['name'] for row in q_cols_info}
        if 'points' not in q_cols:
            conn.execute("ALTER TABLE questions ADD COLUMN points REAL DEFAULT 1.0")
            conn.execute("UPDATE questions SET points = 1.0 WHERE points IS NULL OR points <= 0")

    conn.execute('''
        CREATE TABLE IF NOT EXISTS teacher_student_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            manual_score REAL NOT NULL,
            feedback TEXT DEFAULT '',
            scored_at TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(exam_id, student_id)
        )
    ''')
    tss_cols = {row['name'] for row in conn.execute("PRAGMA table_info(teacher_student_scores)").fetchall()}
    if 'scored_at' not in tss_cols:
        conn.execute("ALTER TABLE teacher_student_scores ADD COLUMN scored_at TEXT DEFAULT ''")
    conn.commit()


def _ensure_group_tables(conn):
    _ensure_users_schema(conn)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            class_id INTEGER,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            invite_code TEXT DEFAULT '',
            allow_text INTEGER DEFAULT 1,
            allow_image INTEGER DEFAULT 1,
            allow_audio INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS study_group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id, user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            msg_type TEXT NOT NULL DEFAULT 'text',
            content TEXT DEFAULT '',
            media_path TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    grp_cols = [row['name'] for row in conn.execute("PRAGMA table_info(study_groups)").fetchall()]
    if 'invite_code' not in grp_cols:
        conn.execute("ALTER TABLE study_groups ADD COLUMN invite_code TEXT DEFAULT ''")

    mem_cols = [row['name'] for row in conn.execute("PRAGMA table_info(study_group_members)").fetchall()]
    if 'role' not in mem_cols:
        conn.execute("ALTER TABLE study_group_members ADD COLUMN role TEXT NOT NULL DEFAULT 'member'")

    groups_without_code = conn.execute(
        "SELECT id, teacher_id FROM study_groups WHERE invite_code IS NULL OR TRIM(invite_code) = ''"
    ).fetchall()
    for g in groups_without_code:
        code = _generate_invite_code()
        conn.execute("UPDATE study_groups SET invite_code = ? WHERE id = ?", (code, g['id']))
        conn.execute(
            "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'admin')",
            (g['id'], g['teacher_id'])
        )

    conn.commit()


def _ensure_assignment_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            creator_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            duration_hours INTEGER NOT NULL DEFAULT 24,
            due_at TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_assignment_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            note TEXT DEFAULT '',
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(assignment_id, user_id)
        )
    ''')
    conn.commit()


def _ensure_attendance_and_dm_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            recorded_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id, attendance_date)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_attendance_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attendance_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'present',
            UNIQUE(attendance_id, user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS teacher_private_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            group_id INTEGER,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


def _ensure_school_management_tables(conn):
    _ensure_users_schema(conn)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_class_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL UNIQUE,
            start_time TEXT NOT NULL DEFAULT '08:00',
            days_of_week TEXT NOT NULL DEFAULT '0,1,2,3,4,5,6',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS school_deputies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            principal_id INTEGER NOT NULL,
            deputy_user_id INTEGER NOT NULL,
            deputy_title TEXT NOT NULL DEFAULT 'ظ…ط¹ط§ظˆظ† ط¢ظ…ظˆط²ط´غŒ',
            school_name TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(principal_id, deputy_user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS school_class_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_by INTEGER NOT NULL,
            class_id INTEGER,
            group_id INTEGER,
            day_name TEXT NOT NULL,
            session_date TEXT NOT NULL,
            class_name TEXT NOT NULL,
            start_time TEXT NOT NULL,
            instructor_name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


def _ensure_poll_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_polls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            creator_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            explanation TEXT DEFAULT '',
            correct_index INTEGER NOT NULL,
            reveal_answer INTEGER DEFAULT 0,
            is_open INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_poll_options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            option_index INTEGER NOT NULL,
            option_text TEXT NOT NULL,
            UNIQUE(poll_id, option_index)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_poll_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            option_index INTEGER NOT NULL,
            voted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(poll_id, user_id)
        )
    ''')
    conn.commit()


def _ensure_notification_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS student_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            notif_type TEXT NOT NULL DEFAULT 'alarm',
            category TEXT NOT NULL DEFAULT 'ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±',
            title TEXT NOT NULL,
            detail TEXT DEFAULT '',
            group_id INTEGER,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


def _create_alarm_notification(conn, student_id, notif_type, category, title, detail='', group_id=None):
    _ensure_notification_tables(conn)
    if not student_id or not title:
        return
    bell_cat = category if "\U0001F514" in (category or "") else f"\U0001F514 {category or 'ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±'}"
    conn.execute('''
        INSERT INTO student_notifications (student_id, notif_type, category, title, detail, group_id, is_read)
        VALUES (?, ?, ?, ?, ?, ?, 0)
    ''', (student_id, notif_type or 'alarm', bell_cat, title, detail, group_id))


def _notify_group_students(conn, group, notif_type, category, title, detail='', exclude_user_id=None):
    _ensure_group_tables(conn)
    _ensure_notification_tables(conn)
    student_ids = set()

    mem_rows = conn.execute('''
        SELECT sgm.user_id
        FROM study_group_members sgm
        JOIN users u ON sgm.user_id = u.id
        WHERE sgm.group_id = ? AND u.role = 'student'
    ''', (group['id'],)).fetchall()
    for r in mem_rows:
        student_ids.add(r['user_id'])

    if group['class_id']:
        cls_rows = conn.execute('''
            SELECT cm.student_id
            FROM class_members cm
            JOIN users u ON cm.student_id = u.id
            WHERE cm.class_id = ? AND u.role = 'student'
        ''', (group['class_id'],)).fetchall()
        for r in cls_rows:
            student_ids.add(r['student_id'])

    for sid in student_ids:
        if exclude_user_id and sid == exclude_user_id:
            continue
        _create_alarm_notification(conn, sid, notif_type, category, title, detail, group_id=group['id'])


def _parse_hhmm_to_today(hhmm_str, base_now):
    try:
        parts = (hhmm_str or "08:00").strip().split(":")
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        return base_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    except Exception:
        return None


def _get_student_alerts(conn, user_id):
    _ensure_assignment_tables(conn)
    _ensure_group_tables(conn)
    _ensure_school_management_tables(conn)
    _ensure_notification_tables(conn)

    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    today_weekday = str(now.weekday())
    today_fa_day = PERSIAN_WEEKDAYS.get(now.weekday(), '')

    alerts = []

    saved_notifs = conn.execute('''
        SELECT id, notif_type, category, title, detail, group_id, is_read, created_at
        FROM student_notifications
        WHERE student_id = ?
        ORDER BY is_read ASC, id DESC LIMIT 25
    ''', (user_id,)).fetchall()

    for n in saved_notifs:
        cat = n['category'] or "ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±"
        if "\U0001F514" not in cat:
            cat = f"\U0001F514 {cat}"
        alerts.append({
            "id": n['id'],
            "type": n['notif_type'] or "alarm",
            "category": cat,
            "title": n['title'],
            "detail": n['detail'] or (n['created_at'][:16] if n['created_at'] else ""),
            "group_id": n['group_id'],
            "is_read": bool(n['is_read']),
            "play_bell": not bool(n['is_read'])
        })

    assignments = conn.execute('''
        SELECT ga.id, ga.title, ga.due_at, sg.id as group_id, sg.name as group_name,
               CASE WHEN gas.id IS NOT NULL THEN 1 ELSE 0 END as is_submitted
        FROM group_assignments ga
        JOIN study_groups sg ON ga.group_id = sg.id
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN group_assignment_submissions gas ON gas.assignment_id = ga.id AND gas.user_id = ?
        WHERE (sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL)
          AND (date(ga.created_at) = ? OR date(ga.due_at) >= ?)
        ORDER BY ga.due_at ASC
    ''', (user_id, user_id, user_id, today_str, today_str)).fetchall()

    for asn in assignments:
        if asn['is_submitted']:
            continue
        try:
            due_dt = datetime.strptime(asn['due_at'], "%Y-%m-%d %H:%M:%S")
        except Exception:
            continue

        rem_seconds = int((due_dt - now).total_seconds())
        if rem_seconds <= 0:
            alerts.append({
                "type": "danger",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± ظ¾ط§غŒط§ظ† ظ…ظ‡ظ„طھ طھع©ظ„غŒظپ",
                "title": f"ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¯ط± ع¯ط±ظˆظ‡ آ«{asn['group_name']}آ» ط¨ظ‡ ظ¾ط§غŒط§ظ† ط±ط³غŒط¯ظ‡ ط§ط³طھ.",
                "detail": "ط¯ط± طµظˆط±طھ ظ†غŒط§ط² ظˆط¶ط¹غŒطھ طھط­ظˆغŒظ„ ط±ط§ ط¨ط±ط±ط³غŒ ع©ظ†غŒط¯.",
                "group_id": asn['group_id'],
                "play_bell": True
            })
        elif 0 < rem_seconds <= 1800:
            mins = max(1, (rem_seconds + 59) // 60)
            alerts.append({
                "type": "danger",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ظ¾ط§غŒط§ظ†غŒ طھع©ظ„غŒظپ",
                "title": f"طھظ†ظ‡ط§ {mins} ط¯ظ‚غŒظ‚ظ‡ (ع©ظ…طھط± ط§ط² غ³غ° ط¯ظ‚غŒظ‚ظ‡) طھط§ ظ¾ط§غŒط§ظ† ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¨ط§ظ‚غŒ ظ…ط§ظ†ط¯ظ‡ ط§ط³طھ!",
                "detail": f"ع¯ط±ظˆظ‡: {asn['group_name']} | ظ…ظ‡ظ„طھ: {asn['due_at'][:16]}",
                "group_id": asn['group_id'],
                "play_bell": True
            })

    sessions = conn.execute('''
        SELECT DISTINCT scs.id, scs.day_name, scs.session_date, scs.class_name,
               scs.start_time, scs.instructor_name, scs.group_id
        FROM school_class_sessions scs
        LEFT JOIN class_members cm ON scs.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN study_group_members sgm ON scs.group_id = sgm.group_id AND sgm.user_id = ?
        WHERE (cm.student_id IS NOT NULL OR sgm.user_id IS NOT NULL OR scs.class_id IS NULL)
    ''', (user_id, user_id)).fetchall()

    matched_session_groups = set()
    for scs in sessions:
        if scs['day_name'] and today_fa_day and scs['day_name'].strip() != today_fa_day:
            continue
        start_dt = _parse_hhmm_to_today(scs['start_time'], now)
        if not start_dt:
            continue
        diff_seconds = int((start_dt - now).total_seconds())
        summary_line = f"{scs['day_name']} - {scs['session_date']} - {scs['class_name']} - ط³ط§ط¹طھ {scs['start_time']} - {scs['instructor_name']}"
        if 0 < diff_seconds <= 1800:
            mins_to_start = max(1, (diff_seconds + 59) // 60)
            alerts.append({
                "type": "warning",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ط´ط±ظˆط¹ ع©ظ„ط§ط³",
                "title": f"طھط§ ط´ط±ظˆط¹ ع©ظ„ط§ط³ آ«{scs['class_name']}آ» ({scs['instructor_name']}) ظپظ‚ط· {mins_to_start} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒ ظ…ط§ظ†ط¯ظ‡ ط§ط³طھ.",
                "detail": summary_line,
                "group_id": scs['group_id'],
                "play_bell": True
            })
            if scs['group_id']:
                matched_session_groups.add(scs['group_id'])
        elif -1800 <= diff_seconds <= 0:
            alerts.append({
                "type": "info",
                "category": "\U0001F514 ط²ظ†ع¯ ط²ظ…ط§ظ† ط­ط¶ظˆط± ط¯ط± ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{scs['class_name']}آ» ط¨ط§ ط­ط¶ظˆط± {scs['instructor_name']} ط¯ط± ط­ط§ظ„ ط¨ط±ع¯ط²ط§ط±غŒ ط§ط³طھ.",
                "detail": summary_line,
                "group_id": scs['group_id'],
                "play_bell": False
            })
            if scs['group_id']:
                matched_session_groups.add(scs['group_id'])

    groups_with_schedule = conn.execute('''
        SELECT DISTINCT sg.id, sg.name,
               COALESCE(gcs.start_time, '08:00') as start_time,
               COALESCE(gcs.days_of_week, '0,1,2,3,4,5,6') as days_of_week
        FROM study_groups sg
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN group_class_schedules gcs ON gcs.group_id = sg.id
        WHERE (sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL)
    ''', (user_id, user_id)).fetchall()

    for grp in groups_with_schedule:
        if grp['id'] in matched_session_groups:
            continue
        active_days = [d.strip() for d in (grp['days_of_week'] or '').split(',') if d.strip()]
        if active_days and today_weekday not in active_days:
            continue

        start_dt = _parse_hhmm_to_today(grp['start_time'], now)
        if not start_dt:
            continue

        diff_seconds = int((start_dt - now).total_seconds())
        if 0 < diff_seconds <= 1800:
            mins_to_start = max(1, (diff_seconds + 59) // 60)
            alerts.append({
                "type": "warning",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ط´ط±ظˆط¹ ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{grp['name']}آ» طھط§ {mins_to_start} ط¯ظ‚غŒظ‚ظ‡ ط¯غŒع¯ط± (ط³ط§ط¹طھ {grp['start_time']}) ط´ط±ظˆط¹ ظ…غŒâ€Œط´ظˆط¯.",
                "detail": "ط¨ط±ط§غŒ ط­ط¶ظˆط± ط¨ظ‡â€Œظ…ظˆظ‚ط¹ ط¯ط± ع©ظ„ط§ط³ ط¢ظ…ط§ط¯ظ‡ ط´ظˆغŒط¯.",
                "group_id": grp['id'],
                "play_bell": True
            })
        elif -1800 <= diff_seconds <= 0:
            alerts.append({
                "type": "info",
                "category": "\U0001F514 ط²ظ†ع¯ ط²ظ…ط§ظ† ط­ط¶ظˆط± ط¯ط± ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{grp['name']}آ» ط§ط² ط³ط§ط¹طھ {grp['start_time']} ط¢ط؛ط§ط² ط´ط¯ظ‡ ط§ط³طھ.",
                "detail": "ط¨ط±ط§غŒ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ ظˆ ظپط¹ط§ظ„غŒطھ ع©ظ„ط§ط³غŒ ظˆط§ط±ط¯ ع¯ط±ظˆظ‡ ط´ظˆغŒط¯.",
                "group_id": grp['id'],
                "play_bell": False
            })

    return alerts


def _format_remaining_time(due_at_str):
    try:
        due_dt = datetime.strptime(due_at_str, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return {"text": "ظ†ط§ظ…ط´ط®طµ", "expired": False, "urgent": False}

    now = datetime.now()
    diff = due_dt - now
    total_seconds = int(diff.total_seconds())

    if total_seconds <= 0:
        return {"text": "ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ ط¨ظ‡ ظ¾ط§غŒط§ظ† ط±ط³غŒط¯ظ‡ ط§ط³طھ", "expired": True, "urgent": False}

    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60

    if hours >= 24:
        days = hours // 24
        rem_h = hours % 24
        text = f"{days} ط±ظˆط² ظˆ {rem_h} ط³ط§ط¹طھ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"
    elif hours > 0:
        text = f"{hours} ط³ط§ط¹طھ ظˆ {minutes} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"
    else:
        text = f"{minutes} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"

    return {
        "text": text,
        "expired": False,
        "urgent": total_seconds <= 1800
    }


def _get_group_assignments_data(conn, group_id, user_id):
    _ensure_assignment_tables(conn)
    today_str = datetime.now().strftime("%Y-%m-%d")

    rows = conn.execute('''
        SELECT ga.*, u.display_name as creator_name,
               (SELECT COUNT(*) FROM group_assignment_submissions gas WHERE gas.assignment_id = ga.id) as submission_count
        FROM group_assignments ga
        JOIN users u ON ga.creator_id = u.id
        WHERE ga.group_id = ?
          AND (date(ga.created_at) = ? OR date(ga.due_at) >= ?)
        ORDER BY ga.due_at ASC, ga.id DESC
    ''', (group_id, today_str, today_str)).fetchall()

    my_subs = conn.execute('''
        SELECT assignment_id, note, submitted_at
        FROM group_assignment_submissions
        WHERE user_id = ?
    ''', (user_id,)).fetchall()
    sub_map = {r['assignment_id']: dict(r) for r in my_subs}

    result = []
    for r in rows:
        item = dict(r)
        rem = _format_remaining_time(r['due_at'])
        item['remaining_text'] = rem['text']
        item['is_expired'] = rem['expired']
        item['is_urgent'] = rem['urgent']
        item['is_submitted'] = r['id'] in sub_map
        item['my_submission'] = sub_map.get(r['id'])
        result.append(item)

    return result


def _get_group_polls_data(conn, group_id, user_id, is_staff):
    _ensure_poll_tables(conn)
    polls = conn.execute('''
        SELECT gp.*, u.display_name as creator_name
        FROM group_polls gp
        JOIN users u ON gp.creator_id = u.id
        WHERE gp.group_id = ?
        ORDER BY gp.id DESC
    ''', (group_id,)).fetchall()

    result = []
    for p in polls:
        options = conn.execute('''
            SELECT option_index, option_text
            FROM group_poll_options
            WHERE poll_id = ?
            ORDER BY option_index ASC
        ''', (p['id'],)).fetchall()

        votes = conn.execute('''
            SELECT gpv.user_id, gpv.option_index, u.display_name
            FROM group_poll_votes gpv
            JOIN users u ON gpv.user_id = u.id
            WHERE gpv.poll_id = ?
            ORDER BY gpv.voted_at ASC
        ''', (p['id'],)).fetchall()

        total_votes = len(votes)
        counts_by_idx = {}
        voters_by_idx = {}
        my_vote_idx = None

        for v in votes:
            idx = v['option_index']
            counts_by_idx[idx] = counts_by_idx.get(idx, 0) + 1
            voters_by_idx.setdefault(idx, []).append(v['display_name'])
            if v['user_id'] == user_id:
                my_vote_idx = idx

        can_see_correct = bool(is_staff or p['reveal_answer'] or (my_vote_idx is not None))

        opt_list = []
        for opt in options:
            idx = opt['option_index']
            cnt = counts_by_idx.get(idx, 0)
            pct = round((cnt / total_votes) * 100, 1) if total_votes > 0 else 0
            opt_list.append({
                'option_index': idx,
                'option_text': opt['option_text'],
                'vote_count': cnt,
                'percent': pct,
                'is_my_choice': (my_vote_idx == idx),
                'is_correct': (idx == p['correct_index']) if can_see_correct else False,
                'voters': voters_by_idx.get(idx, []) if is_staff else []
            })

        item = dict(p)
        item['options'] = opt_list
        item['total_votes'] = total_votes
        item['my_vote_idx'] = my_vote_idx
        item['can_see_correct'] = can_see_correct
        item['is_my_vote_correct'] = (my_vote_idx == p['correct_index']) if my_vote_idx is not None else None
        result.append(item)

    return result


def _build_daily_report_text(conn, group, today_str):
    _ensure_attendance_and_dm_tables(conn)
    _ensure_assignment_tables(conn)

    att_row = conn.execute(
        "SELECT id FROM group_attendance WHERE group_id = ? AND attendance_date = ?",
        (group['id'], today_str)
    ).fetchone()

    absent_names = []
    late_names = []
    if att_row:
        absent_rows = conn.execute('''
            SELECT u.display_name, gar.status
            FROM group_attendance_records gar
            JOIN users u ON gar.user_id = u.id
            WHERE gar.attendance_id = ? AND gar.status IN ('absent', 'late')
            ORDER BY u.display_name ASC
        ''', (att_row['id'],)).fetchall()
        for r in absent_rows:
            if r['status'] == 'absent':
                absent_names.append(r['display_name'])
            elif r['status'] == 'late':
                late_names.append(r['display_name'])

    sub_rows = conn.execute('''
        SELECT DISTINCT u.display_name, ga.title as assignment_title
        FROM group_assignment_submissions gas
        JOIN group_assignments ga ON gas.assignment_id = ga.id
        JOIN users u ON gas.user_id = u.id
        WHERE ga.group_id = ?
          AND (date(ga.created_at) = ? OR date(gas.submitted_at) = ?)
        ORDER BY u.display_name ASC
    ''', (group['id'], today_str, today_str)).fetchall()

    lines = [
        f"ع¯ط²ط§ط±ط´ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ ظˆ طھع©ط§ظ„غŒظپ ع¯ط±ظˆظ‡ آ«{group['name']}آ» â€” طھط§ط±غŒط®: {today_str}",
        "",
        "ط؛ط§غŒط¨غŒظ† ط§ظ…ط±ظˆط²:"
    ]
    if absent_names:
        for name in absent_names:
            lines.append(f"- {name}")
    else:
        lines.append("- ظ…ظˆط±ط¯غŒ ط«ط¨طھ ظ†ط´ط¯ظ‡ ط§ط³طھ")

    if late_names:
        lines.append("")
        lines.append("طھط£ط®غŒط± ط§ظ…ط±ظˆط²:")
        for name in late_names:
            lines.append(f"- {name}")

    lines.append("")
    lines.append("ط§ط±ط³ط§ظ„â€Œع©ظ†ظ†ط¯ع¯ط§ظ† طھع©ط§ظ„غŒظپ ط§ظ…ط±ظˆط²:")
    submitter_names = []
    if sub_rows:
        seen = set()
        for r in sub_rows:
            if r['display_name'] not in submitter_names:
                submitter_names.append(r['display_name'])
            entry = f"{r['display_name']} ({r['assignment_title']})"
            if entry not in seen:
                seen.add(entry)
                lines.append(f"- {entry}")
    else:
        lines.append("- ظ‡ظ†ظˆط² طھع©ظ„غŒظپغŒ طھط­ظˆغŒظ„ ط¯ط§ط¯ظ‡ ظ†ط´ط¯ظ‡ ط§ط³طھ")

    return "\n".join(lines), absent_names, submitter_names


def _send_report_to_teacher_pv(conn, group, sender_id, today_str):
    report_text, _, _ = _build_daily_report_text(conn, group, today_str)
    teacher_id = group['teacher_id']

    conn.execute('''
        INSERT INTO teacher_private_messages (teacher_id, sender_id, group_id, content)
        VALUES (?, ?, ?, ?)
    ''', (teacher_id, sender_id, group['id'], report_text))

    conn.execute('''
        INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
        VALUES (?, ?, 'text', ?, '')
    ''', (group['id'], sender_id, f"[ط§ط±ط³ط§ظ„ ط¨ظ‡ ظ¾غŒâ€ŒظˆغŒ ظ…ط¹ظ„ظ…]\n{report_text}"))
    conn.commit()
    return report_text


def _get_user_group_role(conn, group, user_id, system_role):
    if system_role in ('teacher', 'principal', 'deputy') and group['teacher_id'] == user_id:
        return 'admin'
    row = conn.execute(
        "SELECT role FROM study_group_members WHERE group_id = ? AND user_id = ?",
        (group['id'], user_id)
    ).fetchone()
    if row and row['role'] in GROUP_ROLES:
        return row['role']
    if system_role == 'principal':
        return 'admin'
    if system_role == 'deputy':
        return 'deputy'
    return None


def _is_school_admin_or_deputy(conn, user_id, system_role):
    if system_role in ('principal', 'deputy', 'teacher', 'admin'):
        return True
    _ensure_school_management_tables(conn)
    dep = conn.execute(
        "SELECT 1 FROM school_deputies WHERE deputy_user_id = ?",
        (user_id,)
    ).fetchone()
    return dep is not None


def _add_student_to_class_and_groups(conn, student_id, class_id=None, group_id=None):
    _ensure_group_tables(conn)
    if class_id:
        conn.execute(
            "INSERT OR IGNORE INTO class_members (class_id, student_id) VALUES (?, ?)",
            (class_id, student_id)
        )
        linked_groups = conn.execute(
            "SELECT id FROM study_groups WHERE class_id = ?",
            (class_id,)
        ).fetchall()
        for lg in linked_groups:
            conn.execute(
                "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
                (lg['id'], student_id)
            )
    if group_id:
        conn.execute(
            "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
            (group_id, student_id)
        )


def _allowed_file(filename, allowed_set):
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].strip().lower()
    return ext in allowed_set


from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime, timedelta
import os
import secrets
import unicodedata
from database import init_db, get_db, generate_class_code

app = Flask(__name__)
app.secret_key = os.environ.get("RASA_SECRET_KEY", "rasa-stable-session-key-2026")

ALLOWED_IMAGE_EXTS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_AUDIO_EXTS = {'mp3', 'wav', 'ogg', 'm4a', 'webm'}

GROUP_STICKERS = [
    '\U0001F44D',  # ًں‘چ
    '\U0001F44F',  # ًں‘ڈ
    '\U0001F389',  # ًںژ‰
    '\U0001F4A1',  # ًں’،
    '\u2753',      # â‌“
    '\u2705',      # âœ…
    '\U0001F525',  # ًں”¥
    '\u2764\uFE0F',# â‌¤ï¸ڈ
    '\U0001F64F',  # ًں™ڈ
    '\U0001F3AF',  # ًںژ¯
]

GROUP_ROLES = {
    'member': 'ط¹ط¶ظˆ',
    'secretary': 'ط¯ط¨غŒط±',
    'deputy': 'ظ…ط¹ط§ظˆظ†',
    'admin': 'ظ…ط¯غŒط±',
}
GROUP_STAFF_ROLES = {'admin', 'deputy', 'secretary'}
GROUP_MANAGER_ROLES = {'admin', 'deputy'}

PERSIAN_WEEKDAYS = {
    0: 'ط¯ظˆط´ظ†ط¨ظ‡',
    1: 'ط³ظ‡â€Œط´ظ†ط¨ظ‡',
    2: 'ع†ظ‡ط§ط±ط´ظ†ط¨ظ‡',
    3: 'ظ¾ظ†ط¬â€Œط´ظ†ط¨ظ‡',
    4: 'ط¬ظ…ط¹ظ‡',
    5: 'ط´ظ†ط¨ظ‡',
    6: 'غŒع©â€Œط´ظ†ط¨ظ‡',
}

init_db()


def _norm_emoji(val):
    if not val:
        return ''
    s = unicodedata.normalize('NFC', str(val).strip())
    return s.replace('\uFE0F', '')


ALLOWED_STICKER_SET = {_norm_emoji(st): st for st in GROUP_STICKERS}


def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash("ظ„ط·ظپط§ظ‹ ط§ط¨طھط¯ط§ ظˆط§ط±ط¯ ط­ط³ط§ط¨ ع©ط§ط±ط¨ط±غŒ ط®ظˆط¯ ط´ظˆغŒط¯.", "warning")
                return redirect(url_for('auth'))
            user_role = session.get('role')
            if role:
                if isinstance(role, (list, tuple, set)):
                    if user_role not in role:
                        flash("ط´ظ…ط§ ظ…ط¬ظˆط² ط¯ط³طھط±ط³غŒ ط¨ظ‡ ط§غŒظ† ط¨ط®ط´ ط±ط§ ظ†ط¯ط§ط±غŒط¯.", "danger")
                        return redirect(url_for('index'))
                elif user_role != role:
                    flash("ط´ظ…ط§ ظ…ط¬ظˆط² ط¯ط³طھط±ط³غŒ ط¨ظ‡ ط§غŒظ† ط¨ط®ط´ ط±ط§ ظ†ط¯ط§ط±غŒط¯.", "danger")
                    return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def _safe_int(val, default=0):
    if val is None:
        return default
    s = str(val).strip()
    if not s:
        return default
    try:
        return int(float(s))
    except (ValueError, TypeError):
        return default


def _safe_float(val, default=1.0, min_val=0.0, max_val=100.0):
    if val is None:
        return default
    s = str(val).strip()
    if not s:
        return default
    try:
        num = float(s)
    except (ValueError, TypeError):
        return default
    return max(min_val, min(num, max_val))


def _normalize_option(val):
    s = (str(val) if val is not None else '').strip().upper()
    mapping = {'1': 'A', '2': 'B', '3': 'C', '4': 'D'}
    return mapping.get(s, s)


def _generate_invite_code():
    return secrets.token_urlsafe(6).replace('-', '').replace('_', '').upper()[:10]


def _extract_invite_code(raw_val):
    cleaned = (raw_val or '').strip().rstrip('/')
    if not cleaned:
        return ''
    tail = cleaned.split('/')[-1].split('?')[0].split('#')[0].strip()
    return tail.upper()


def _ensure_users_schema(conn):
    cols_info = conn.execute("PRAGMA table_info(users)").fetchall()
    if not cols_info:
        return
    col_names = {row['name'] for row in cols_info}
    if 'school_name' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN school_name TEXT DEFAULT ''")
    if 'specialty' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN specialty TEXT DEFAULT ''")
    if 'grade_id' not in col_names:
        conn.execute("ALTER TABLE users ADD COLUMN grade_id INTEGER DEFAULT 8")
    conn.commit()


def _ensure_exams_and_questions_schema(conn):
    exam_cols_info = conn.execute("PRAGMA table_info(exams)").fetchall()
    if exam_cols_info:
        exam_cols = {row['name'] for row in exam_cols_info}
        if 'creator_id' not in exam_cols:
            conn.execute("ALTER TABLE exams ADD COLUMN creator_id INTEGER")
            if 'teacher_id' in exam_cols:
                conn.execute("UPDATE exams SET creator_id = teacher_id WHERE creator_id IS NULL")
        if 'is_published' not in exam_cols:
            conn.execute("ALTER TABLE exams ADD COLUMN is_published INTEGER DEFAULT 1")

    q_cols_info = conn.execute("PRAGMA table_info(questions)").fetchall()
    if q_cols_info:
        q_cols = {row['name'] for row in q_cols_info}
        if 'points' not in q_cols:
            conn.execute("ALTER TABLE questions ADD COLUMN points REAL DEFAULT 1.0")
            conn.execute("UPDATE questions SET points = 1.0 WHERE points IS NULL OR points <= 0")

    conn.execute('''
        CREATE TABLE IF NOT EXISTS teacher_student_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            manual_score REAL NOT NULL,
            feedback TEXT DEFAULT '',
            scored_at TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(exam_id, student_id)
        )
    ''')
    tss_cols = {row['name'] for row in conn.execute("PRAGMA table_info(teacher_student_scores)").fetchall()}
    if 'scored_at' not in tss_cols:
        conn.execute("ALTER TABLE teacher_student_scores ADD COLUMN scored_at TEXT DEFAULT ''")
    conn.commit()


def _ensure_group_tables(conn):
    _ensure_users_schema(conn)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            class_id INTEGER,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            invite_code TEXT DEFAULT '',
            allow_text INTEGER DEFAULT 1,
            allow_image INTEGER DEFAULT 1,
            allow_audio INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS study_group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id, user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            msg_type TEXT NOT NULL DEFAULT 'text',
            content TEXT DEFAULT '',
            media_path TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    grp_cols = [row['name'] for row in conn.execute("PRAGMA table_info(study_groups)").fetchall()]
    if 'invite_code' not in grp_cols:
        conn.execute("ALTER TABLE study_groups ADD COLUMN invite_code TEXT DEFAULT ''")

    mem_cols = [row['name'] for row in conn.execute("PRAGMA table_info(study_group_members)").fetchall()]
    if 'role' not in mem_cols:
        conn.execute("ALTER TABLE study_group_members ADD COLUMN role TEXT NOT NULL DEFAULT 'member'")

    groups_without_code = conn.execute(
        "SELECT id, teacher_id FROM study_groups WHERE invite_code IS NULL OR TRIM(invite_code) = ''"
    ).fetchall()
    for g in groups_without_code:
        code = _generate_invite_code()
        conn.execute("UPDATE study_groups SET invite_code = ? WHERE id = ?", (code, g['id']))
        conn.execute(
            "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'admin')",
            (g['id'], g['teacher_id'])
        )

    conn.commit()


def _ensure_assignment_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            creator_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            duration_hours INTEGER NOT NULL DEFAULT 24,
            due_at TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_assignment_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            note TEXT DEFAULT '',
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(assignment_id, user_id)
        )
    ''')
    conn.commit()


def _ensure_attendance_and_dm_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            recorded_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id, attendance_date)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_attendance_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attendance_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'present',
            UNIQUE(attendance_id, user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS teacher_private_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            group_id INTEGER,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


def _ensure_school_management_tables(conn):
    _ensure_users_schema(conn)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_class_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL UNIQUE,
            start_time TEXT NOT NULL DEFAULT '08:00',
            days_of_week TEXT NOT NULL DEFAULT '0,1,2,3,4,5,6',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS school_deputies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            principal_id INTEGER NOT NULL,
            deputy_user_id INTEGER NOT NULL,
            deputy_title TEXT NOT NULL DEFAULT 'ظ…ط¹ط§ظˆظ† ط¢ظ…ظˆط²ط´غŒ',
            school_name TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(principal_id, deputy_user_id)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS school_class_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_by INTEGER NOT NULL,
            class_id INTEGER,
            group_id INTEGER,
            day_name TEXT NOT NULL,
            session_date TEXT NOT NULL,
            class_name TEXT NOT NULL,
            start_time TEXT NOT NULL,
            instructor_name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


def _ensure_poll_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_polls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            creator_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            explanation TEXT DEFAULT '',
            correct_index INTEGER NOT NULL,
            reveal_answer INTEGER DEFAULT 0,
            is_open INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_poll_options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            option_index INTEGER NOT NULL,
            option_text TEXT NOT NULL,
            UNIQUE(poll_id, option_index)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS group_poll_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            option_index INTEGER NOT NULL,
            voted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(poll_id, user_id)
        )
    ''')
    conn.commit()


def _ensure_notification_tables(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS student_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            notif_type TEXT NOT NULL DEFAULT 'alarm',
            category TEXT NOT NULL DEFAULT 'ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±',
            title TEXT NOT NULL,
            detail TEXT DEFAULT '',
            group_id INTEGER,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
def _ensure_direct_messages_schema(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS direct_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            recipient_id INTEGER NOT NULL,
            message_text TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_dm_pair_created
        ON direct_messages (sender_id, recipient_id, created_at)
    ''')
    conn.commit()
def _create_alarm_notification(conn, student_id, notif_type, category, title, detail='', group_id=None):
    _ensure_notification_tables(conn)
    if not student_id or not title:
        return
    bell_cat = category if "\U0001F514" in (category or "") else f"\U0001F514 {category or 'ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±'}"
    conn.execute('''
        INSERT INTO student_notifications (student_id, notif_type, category, title, detail, group_id, is_read)
        VALUES (?, ?, ?, ?, ?, ?, 0)
    ''', (student_id, notif_type or 'alarm', bell_cat, title, detail, group_id))


def _notify_group_students(conn, group, notif_type, category, title, detail='', exclude_user_id=None):
    _ensure_group_tables(conn)
    _ensure_notification_tables(conn)
    student_ids = set()

    mem_rows = conn.execute('''
        SELECT sgm.user_id
        FROM study_group_members sgm
        JOIN users u ON sgm.user_id = u.id
        WHERE sgm.group_id = ? AND u.role = 'student'
    ''', (group['id'],)).fetchall()
    for r in mem_rows:
        student_ids.add(r['user_id'])

    if group['class_id']:
        cls_rows = conn.execute('''
            SELECT cm.student_id
            FROM class_members cm
            JOIN users u ON cm.student_id = u.id
            WHERE cm.class_id = ? AND u.role = 'student'
        ''', (group['class_id'],)).fetchall()
        for r in cls_rows:
            student_ids.add(r['student_id'])

    for sid in student_ids:
        if exclude_user_id and sid == exclude_user_id:
            continue
        _create_alarm_notification(conn, sid, notif_type, category, title, detail, group_id=group['id'])


def _parse_hhmm_to_today(hhmm_str, base_now):
    try:
        parts = (hhmm_str or "08:00").strip().split(":")
        hour = int(parts[0])
        minute = int(parts[1]) if len(parts) > 1 else 0
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        return base_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    except Exception:
        return None


def _get_student_alerts(conn, user_id):
    _ensure_assignment_tables(conn)
    _ensure_group_tables(conn)
    _ensure_school_management_tables(conn)
    _ensure_notification_tables(conn)

    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    today_weekday = str(now.weekday())
    today_fa_day = PERSIAN_WEEKDAYS.get(now.weekday(), '')

    alerts = []

    saved_notifs = conn.execute('''
        SELECT id, notif_type, category, title, detail, group_id, is_read, created_at
        FROM student_notifications
        WHERE student_id = ?
        ORDER BY is_read ASC, id DESC LIMIT 25
    ''', (user_id,)).fetchall()

    for n in saved_notifs:
        cat = n['category'] or "ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±"
        if "\U0001F514" not in cat:
            cat = f"\U0001F514 {cat}"
        alerts.append({
            "id": n['id'],
            "type": n['notif_type'] or "alarm",
            "category": cat,
            "title": n['title'],
            "detail": n['detail'] or (n['created_at'][:16] if n['created_at'] else ""),
            "group_id": n['group_id'],
            "is_read": bool(n['is_read']),
            "play_bell": not bool(n['is_read'])
        })

    assignments = conn.execute('''
        SELECT ga.id, ga.title, ga.due_at, sg.id as group_id, sg.name as group_name,
               CASE WHEN gas.id IS NOT NULL THEN 1 ELSE 0 END as is_submitted
        FROM group_assignments ga
        JOIN study_groups sg ON ga.group_id = sg.id
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN group_assignment_submissions gas ON gas.assignment_id = ga.id AND gas.user_id = ?
        WHERE (sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL)
          AND (date(ga.created_at) = ? OR date(ga.due_at) >= ?)
        ORDER BY ga.due_at ASC
    ''', (user_id, user_id, user_id, today_str, today_str)).fetchall()

    for asn in assignments:
        if asn['is_submitted']:
            continue
        try:
            due_dt = datetime.strptime(asn['due_at'], "%Y-%m-%d %H:%M:%S")
        except Exception:
            continue

        rem_seconds = int((due_dt - now).total_seconds())
        if rem_seconds <= 0:
            alerts.append({
                "type": "danger",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± ظ¾ط§غŒط§ظ† ظ…ظ‡ظ„طھ طھع©ظ„غŒظپ",
                "title": f"ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¯ط± ع¯ط±ظˆظ‡ آ«{asn['group_name']}آ» ط¨ظ‡ ظ¾ط§غŒط§ظ† ط±ط³غŒط¯ظ‡ ط§ط³طھ.",
                "detail": "ط¯ط± طµظˆط±طھ ظ†غŒط§ط² ظˆط¶ط¹غŒطھ طھط­ظˆغŒظ„ ط±ط§ ط¨ط±ط±ط³غŒ ع©ظ†غŒط¯.",
                "group_id": asn['group_id'],
                "play_bell": True
            })
        elif 0 < rem_seconds <= 1800:
            mins = max(1, (rem_seconds + 59) // 60)
            alerts.append({
                "type": "danger",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ظ¾ط§غŒط§ظ†غŒ طھع©ظ„غŒظپ",
                "title": f"طھظ†ظ‡ط§ {mins} ط¯ظ‚غŒظ‚ظ‡ (ع©ظ…طھط± ط§ط² غ³غ° ط¯ظ‚غŒظ‚ظ‡) طھط§ ظ¾ط§غŒط§ظ† ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¨ط§ظ‚غŒ ظ…ط§ظ†ط¯ظ‡ ط§ط³طھ!",
                "detail": f"ع¯ط±ظˆظ‡: {asn['group_name']} | ظ…ظ‡ظ„طھ: {asn['due_at'][:16]}",
                "group_id": asn['group_id'],
                "play_bell": True
            })

    sessions = conn.execute('''
        SELECT DISTINCT scs.id, scs.day_name, scs.session_date, scs.class_name,
               scs.start_time, scs.instructor_name, scs.group_id
        FROM school_class_sessions scs
        LEFT JOIN class_members cm ON scs.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN study_group_members sgm ON scs.group_id = sgm.group_id AND sgm.user_id = ?
        WHERE (cm.student_id IS NOT NULL OR sgm.user_id IS NOT NULL OR scs.class_id IS NULL)
    ''', (user_id, user_id)).fetchall()

    matched_session_groups = set()
    for scs in sessions:
        if scs['day_name'] and today_fa_day and scs['day_name'].strip() != today_fa_day:
            continue
        start_dt = _parse_hhmm_to_today(scs['start_time'], now)
        if not start_dt:
            continue
        diff_seconds = int((start_dt - now).total_seconds())
        summary_line = f"{scs['day_name']} - {scs['session_date']} - {scs['class_name']} - ط³ط§ط¹طھ {scs['start_time']} - {scs['instructor_name']}"
        if 0 < diff_seconds <= 1800:
            mins_to_start = max(1, (diff_seconds + 59) // 60)
            alerts.append({
                "type": "warning",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ط´ط±ظˆط¹ ع©ظ„ط§ط³",
                "title": f"طھط§ ط´ط±ظˆط¹ ع©ظ„ط§ط³ آ«{scs['class_name']}آ» ({scs['instructor_name']}) ظپظ‚ط· {mins_to_start} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒ ظ…ط§ظ†ط¯ظ‡ ط§ط³طھ.",
                "detail": summary_line,
                "group_id": scs['group_id'],
                "play_bell": True
            })
            if scs['group_id']:
                matched_session_groups.add(scs['group_id'])
        elif -1800 <= diff_seconds <= 0:
            alerts.append({
                "type": "info",
                "category": "\U0001F514 ط²ظ†ع¯ ط²ظ…ط§ظ† ط­ط¶ظˆط± ط¯ط± ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{scs['class_name']}آ» ط¨ط§ ط­ط¶ظˆط± {scs['instructor_name']} ط¯ط± ط­ط§ظ„ ط¨ط±ع¯ط²ط§ط±غŒ ط§ط³طھ.",
                "detail": summary_line,
                "group_id": scs['group_id'],
                "play_bell": False
            })
            if scs['group_id']:
                matched_session_groups.add(scs['group_id'])

    groups_with_schedule = conn.execute('''
        SELECT DISTINCT sg.id, sg.name,
               COALESCE(gcs.start_time, '08:00') as start_time,
               COALESCE(gcs.days_of_week, '0,1,2,3,4,5,6') as days_of_week
        FROM study_groups sg
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN group_class_schedules gcs ON gcs.group_id = sg.id
        WHERE (sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL)
    ''', (user_id, user_id)).fetchall()

    for grp in groups_with_schedule:
        if grp['id'] in matched_session_groups:
            continue
        active_days = [d.strip() for d in (grp['days_of_week'] or '').split(',') if d.strip()]
        if active_days and today_weekday not in active_days:
            continue

        start_dt = _parse_hhmm_to_today(grp['start_time'], now)
        if not start_dt:
            continue

        diff_seconds = int((start_dt - now).total_seconds())
        if 0 < diff_seconds <= 1800:
            mins_to_start = max(1, (diff_seconds + 59) // 60)
            alerts.append({
                "type": "warning",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ط´ط±ظˆط¹ ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{grp['name']}آ» طھط§ {mins_to_start} ط¯ظ‚غŒظ‚ظ‡ ط¯غŒع¯ط± (ط³ط§ط¹طھ {grp['start_time']}) ط´ط±ظˆط¹ ظ…غŒâ€Œط´ظˆط¯.",
                "detail": "ط¨ط±ط§غŒ ط­ط¶ظˆط± ط¨ظ‡â€Œظ…ظˆظ‚ط¹ ط¯ط± ع©ظ„ط§ط³ ط¢ظ…ط§ط¯ظ‡ ط´ظˆغŒط¯.",
                "group_id": grp['id'],
                "play_bell": True
            })
        elif -1800 <= diff_seconds <= 0:
            alerts.append({
                "type": "info",
                "category": "\U0001F514 ط²ظ†ع¯ ط²ظ…ط§ظ† ط­ط¶ظˆط± ط¯ط± ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{grp['name']}آ» ط§ط² ط³ط§ط¹طھ {grp['start_time']} ط¢ط؛ط§ط² ط´ط¯ظ‡ ط§ط³طھ.",
                "detail": "ط¨ط±ط§غŒ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ ظˆ ظپط¹ط§ظ„غŒطھ ع©ظ„ط§ط³غŒ ظˆط§ط±ط¯ ع¯ط±ظˆظ‡ ط´ظˆغŒط¯.",
                "group_id": grp['id'],
                "play_bell": False
            })

    return alerts


def _format_remaining_time(due_at_str):
    try:
        due_dt = datetime.strptime(due_at_str, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return {"text": "ظ†ط§ظ…ط´ط®طµ", "expired": False, "urgent": False}

    now = datetime.now()
    diff = due_dt - now
    total_seconds = int(diff.total_seconds())

    if total_seconds <= 0:
        return {"text": "ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ ط¨ظ‡ ظ¾ط§غŒط§ظ† ط±ط³غŒط¯ظ‡ ط§ط³طھ", "expired": True, "urgent": False}

    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60

    if hours >= 24:
        days = hours // 24
        rem_h = hours % 24
        text = f"{days} ط±ظˆط² ظˆ {rem_h} ط³ط§ط¹طھ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"
    elif hours > 0:
        text = f"{hours} ط³ط§ط¹طھ ظˆ {minutes} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"
    else:
        text = f"{minutes} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒâ€Œظ…ط§ظ†ط¯ظ‡"

    return {
        "text": text,
        "expired": False,
        "urgent": total_seconds <= 1800
    }


def _get_group_assignments_data(conn, group_id, user_id):
    _ensure_assignment_tables(conn)
    today_str = datetime.now().strftime("%Y-%m-%d")

    rows = conn.execute('''
        SELECT ga.*, u.display_name as creator_name,
               (SELECT COUNT(*) FROM group_assignment_submissions gas WHERE gas.assignment_id = ga.id) as submission_count
        FROM group_assignments ga
        JOIN users u ON ga.creator_id = u.id
        WHERE ga.group_id = ?
          AND (date(ga.created_at) = ? OR date(ga.due_at) >= ?)
        ORDER BY ga.due_at ASC, ga.id DESC
    ''', (group_id, today_str, today_str)).fetchall()

    my_subs = conn.execute('''
        SELECT assignment_id, note, submitted_at
        FROM group_assignment_submissions
        WHERE user_id = ?
    ''', (user_id,)).fetchall()
    sub_map = {r['assignment_id']: dict(r) for r in my_subs}

    result = []
    for r in rows:
        item = dict(r)
        rem = _format_remaining_time(r['due_at'])
        item['remaining_text'] = rem['text']
        item['is_expired'] = rem['expired']
        item['is_urgent'] = rem['urgent']
        item['is_submitted'] = r['id'] in sub_map
        item['my_submission'] = sub_map.get(r['id'])
        result.append(item)

    return result


def _get_group_polls_data(conn, group_id, user_id, is_staff):
    _ensure_poll_tables(conn)
    polls = conn.execute('''
        SELECT gp.*, u.display_name as creator_name
        FROM group_polls gp
        JOIN users u ON gp.creator_id = u.id
        WHERE gp.group_id = ?
        ORDER BY gp.id DESC
    ''', (group_id,)).fetchall()

    result = []
    for p in polls:
        options = conn.execute('''
            SELECT option_index, option_text
            FROM group_poll_options
            WHERE poll_id = ?
            ORDER BY option_index ASC
        ''', (p['id'],)).fetchall()

        votes = conn.execute('''
            SELECT gpv.user_id, gpv.option_index, u.display_name
            FROM group_poll_votes gpv
            JOIN users u ON gpv.user_id = u.id
            WHERE gpv.poll_id = ?
            ORDER BY gpv.voted_at ASC
        ''', (p['id'],)).fetchall()

        total_votes = len(votes)
        counts_by_idx = {}
        voters_by_idx = {}
        my_vote_idx = None

        for v in votes:
            idx = v['option_index']
            counts_by_idx[idx] = counts_by_idx.get(idx, 0) + 1
            voters_by_idx.setdefault(idx, []).append(v['display_name'])
            if v['user_id'] == user_id:
                my_vote_idx = idx

        can_see_correct = bool(is_staff or p['reveal_answer'] or (my_vote_idx is not None))

        opt_list = []
        for opt in options:
            idx = opt['option_index']
            cnt = counts_by_idx.get(idx, 0)
            pct = round((cnt / total_votes) * 100, 1) if total_votes > 0 else 0
            opt_list.append({
                'option_index': idx,
                'option_text': opt['option_text'],
                'vote_count': cnt,
                'percent': pct,
                'is_my_choice': (my_vote_idx == idx),
                'is_correct': (idx == p['correct_index']) if can_see_correct else False,
                'voters': voters_by_idx.get(idx, []) if is_staff else []
            })

        item = dict(p)
        item['options'] = opt_list
        item['total_votes'] = total_votes
        item['my_vote_idx'] = my_vote_idx
        item['can_see_correct'] = can_see_correct
        item['is_my_vote_correct'] = (my_vote_idx == p['correct_index']) if my_vote_idx is not None else None
        result.append(item)

    return result


def _build_daily_report_text(conn, group, today_str):
    _ensure_attendance_and_dm_tables(conn)
    _ensure_assignment_tables(conn)

    att_row = conn.execute(
        "SELECT id FROM group_attendance WHERE group_id = ? AND attendance_date = ?",
        (group['id'], today_str)
    ).fetchone()

    absent_names = []
    late_names = []
    if att_row:
        absent_rows = conn.execute('''
            SELECT u.display_name, gar.status
            FROM group_attendance_records gar
            JOIN users u ON gar.user_id = u.id
            WHERE gar.attendance_id = ? AND gar.status IN ('absent', 'late')
            ORDER BY u.display_name ASC
        ''', (att_row['id'],)).fetchall()
        for r in absent_rows:
            if r['status'] == 'absent':
                absent_names.append(r['display_name'])
            elif r['status'] == 'late':
                late_names.append(r['display_name'])

    sub_rows = conn.execute('''
        SELECT DISTINCT u.display_name, ga.title as assignment_title
        FROM group_assignment_submissions gas
        JOIN group_assignments ga ON gas.assignment_id = ga.id
        JOIN users u ON gas.user_id = u.id
        WHERE ga.group_id = ?
          AND (date(ga.created_at) = ? OR date(gas.submitted_at) = ?)
        ORDER BY u.display_name ASC
    ''', (group['id'], today_str, today_str)).fetchall()

    lines = [
        f"ع¯ط²ط§ط±ط´ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ ظˆ طھع©ط§ظ„غŒظپ ع¯ط±ظˆظ‡ آ«{group['name']}آ» â€” طھط§ط±غŒط®: {today_str}",
        "",
        "ط؛ط§غŒط¨غŒظ† ط§ظ…ط±ظˆط²:"
    ]
    if absent_names:
        for name in absent_names:
            lines.append(f"- {name}")
    else:
        lines.append("- ظ…ظˆط±ط¯غŒ ط«ط¨طھ ظ†ط´ط¯ظ‡ ط§ط³طھ")

    if late_names:
        lines.append("")
        lines.append("طھط£ط®غŒط± ط§ظ…ط±ظˆط²:")
        for name in late_names:
            lines.append(f"- {name}")

    lines.append("")
    lines.append("ط§ط±ط³ط§ظ„â€Œع©ظ†ظ†ط¯ع¯ط§ظ† طھع©ط§ظ„غŒظپ ط§ظ…ط±ظˆط²:")
    submitter_names = []
    if sub_rows:
        seen = set()
        for r in sub_rows:
            if r['display_name'] not in submitter_names:
                submitter_names.append(r['display_name'])
            entry = f"{r['display_name']} ({r['assignment_title']})"
            if entry not in seen:
                seen.add(entry)
                lines.append(f"- {entry}")
    else:
        lines.append("- ظ‡ظ†ظˆط² طھع©ظ„غŒظپغŒ طھط­ظˆغŒظ„ ط¯ط§ط¯ظ‡ ظ†ط´ط¯ظ‡ ط§ط³طھ")

    return "\n".join(lines), absent_names, submitter_names


def _send_report_to_teacher_pv(conn, group, sender_id, today_str):
    report_text, _, _ = _build_daily_report_text(conn, group, today_str)
    teacher_id = group['teacher_id']

    conn.execute('''
        INSERT INTO teacher_private_messages (teacher_id, sender_id, group_id, content)
        VALUES (?, ?, ?, ?)
    ''', (teacher_id, sender_id, group['id'], report_text))

    conn.execute('''
        INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
        VALUES (?, ?, 'text', ?, '')
    ''', (group['id'], sender_id, f"[ط§ط±ط³ط§ظ„ ط¨ظ‡ ظ¾غŒâ€ŒظˆغŒ ظ…ط¹ظ„ظ…]\n{report_text}"))
    conn.commit()
    return report_text


def _get_user_group_role(conn, group, user_id, system_role):
    if system_role in ('teacher', 'principal', 'deputy') and group['teacher_id'] == user_id:
        return 'admin'
    row = conn.execute(
        "SELECT role FROM study_group_members WHERE group_id = ? AND user_id = ?",
        (group['id'], user_id)
    ).fetchone()
    if row and row['role'] in GROUP_ROLES:
        return row['role']
    if system_role == 'principal':
        return 'admin'
    if system_role == 'deputy':
        return 'deputy'
    return None


def _is_school_admin_or_deputy(conn, user_id, system_role):
    if system_role in ('principal', 'deputy', 'teacher', 'admin'):
        return True
    _ensure_school_management_tables(conn)
    dep = conn.execute(
        "SELECT 1 FROM school_deputies WHERE deputy_user_id = ?",
        (user_id,)
    ).fetchone()
    return dep is not None


def _add_student_to_class_and_groups(conn, student_id, class_id=None, group_id=None):
    _ensure_group_tables(conn)
    if class_id:
        conn.execute(
            "INSERT OR IGNORE INTO class_members (class_id, student_id) VALUES (?, ?)",
            (class_id, student_id)
        )
        linked_groups = conn.execute(
            "SELECT id FROM study_groups WHERE class_id = ?",
            (class_id,)
        ).fetchall()
        for lg in linked_groups:
            conn.execute(
                "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
                (lg['id'], student_id)
            )
    if group_id:
        conn.execute(
            "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
            (group_id, student_id)
        )


def _allowed_file(filename, allowed_set):
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].strip().lower()
    return ext in allowed_set


def _save_group_media(file_storage, allowed_set):
    if not file_storage or not file_storage.filename:
        return None
    if not _allowed_file(file_storage.filename, allowed_set):
        return None
    safe_name = secure_filename(file_storage.filename)
    if not safe_name:
        ext = file_storage.filename.rsplit('.', 1)[1].strip().lower()
        safe_name = f"media.{ext}"
    unique_name = f"{secrets.token_hex(8)}_{safe_name}"
    upload_folder = os.path.join(app.root_path, 'static', 'uploads', 'group_media')
    os.makedirs(upload_folder, exist_ok=True)
    abs_path = os.path.join(upload_folder, unique_name)
    file_storage.save(abs_path)
    return f"uploads/group_media/{unique_name}"
def _ensure_subject_analysis_schema(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS student_subject_terms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject_name TEXT NOT NULL,
            midterm1 REAL DEFAULT 0.0,
            term1 REAL DEFAULT 0.0,
            midterm2 REAL DEFAULT 0.0,
            term2 REAL DEFAULT 0.0,
            class_midterm1 REAL DEFAULT 15.0,
            class_term1 REAL DEFAULT 15.5,
            class_midterm2 REAL DEFAULT 15.0,
            class_term2 REAL DEFAULT 16.0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(student_id, subject_name)
        )
    ''')
    conn.commit()


def _seed_sample_subject_terms_if_empty(conn, student_id):
    _ensure_subject_analysis_schema(conn)
    existing = conn.execute(
        "SELECT COUNT(*) AS cnt FROM student_subject_terms WHERE student_id = ?",
        (student_id,)
    ).fetchone()
    if existing and existing['cnt'] > 0:
        return

    default_rows = [
        ("ظ…ط¯ط§ط±ظ‡ط§غŒ ظ…ظ†ط·ظ‚غŒ", 12.5, 13.0, 13.5, 14.0, 15.2, 15.8, 15.5, 16.2),
        ("ط§ظ„ع©طھط±ظˆظ†غŒع©", 16.5, 17.5, 17.0, 18.5, 15.0, 15.5, 15.8, 16.0),
        ("ط±غŒط§ط¶غŒ", 11.0, 12.0, 12.5, 13.5, 14.8, 15.2, 15.0, 15.6),
        ("ط¹ظ„ظˆظ… ظˆ ط¢ط²ظ…ط§غŒط´ع¯ط§ظ‡", 17.0, 17.5, 18.0, 18.5, 15.5, 16.0, 16.2, 16.5),
    ]
    for subj, m1, t1, m2, t2, cm1, ct1, cm2, ct2 in default_rows:
        conn.execute('''
            INSERT OR IGNORE INTO student_subject_terms
                (student_id, subject_name, midterm1, term1, midterm2, term2,
                 class_midterm1, class_term1, class_midterm2, class_term2)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (student_id, subj, m1, t1, m2, t2, cm1, ct1, cm2, ct2))
    conn.commit()


@app.route('/student/smart-analysis', methods=['GET', 'POST'])
@login_required(role=['student'])
def student_smart_analysis():
    conn = get_db()
    user_id = session.get('user_id')
    _seed_sample_subject_terms_if_empty(conn, user_id)

    if request.method == 'POST':
        action = (request.form.get('action') or '').strip()
        if action == 'save_term_scores':
            subject_name = (request.form.get('subject_name') or '').strip()
            m1 = _safe_float(request.form.get('midterm1'), 0.0, 0.0, 20.0)
            t1 = _safe_float(request.form.get('term1'), 0.0, 0.0, 20.0)
            m2 = _safe_float(request.form.get('midterm2'), 0.0, 0.0, 20.0)
            t2 = _safe_float(request.form.get('term2'), 0.0, 0.0, 20.0)

            if subject_name:
                existing_row = conn.execute(
                    "SELECT id FROM student_subject_terms WHERE student_id = ? AND subject_name = ?",
                    (user_id, subject_name)
                ).fetchone()
                if existing_row:
                    conn.execute('''
                        UPDATE student_subject_terms
                        SET midterm1 = ?, term1 = ?, midterm2 = ?, term2 = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    ''', (round(m1, 2), round(t1, 2), round(m2, 2), round(t2, 2), existing_row['id']))
                else:
                    conn.execute('''
                        INSERT INTO student_subject_terms
                            (student_id, subject_name, midterm1, term1, midterm2, term2)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (user_id, subject_name, round(m1, 2), round(t1, 2), round(m2, 2), round(t2, 2)))
                conn.commit()
                flash(f"ظ†ظ…ط±ط§طھ ط¯ط±ط³ آ«{subject_name}آ» ط°ط®غŒط±ظ‡ ظˆ طھط­ظ„غŒظ„ ظ…ط¬ط¯ط¯ ط§ظ†ط¬ط§ظ… ط´ط¯.", "success")
        conn.close()
        return redirect(url_for('student_smart_analysis'))

    rows = conn.execute('''
        SELECT id, subject_name, midterm1, term1, midterm2, term2,
               class_midterm1, class_term1, class_midterm2, class_term2
        FROM student_subject_terms
        WHERE student_id = ?
        ORDER BY id ASC
    ''', (user_id,)).fetchall()
    conn.close()

    subjects_analysis = []
    strengths = []
    weaknesses = []
    study_more_list = []
    review_only_list = []

    for r in rows:
        m1 = float(r['midterm1'] or 0.0)
        t1 = float(r['term1'] or 0.0)
        m2 = float(r['midterm2'] or 0.0)
        t2 = float(r['term2'] or 0.0)

        cm1 = float(r['class_midterm1'] or 15.0)
        ct1 = float(r['class_term1'] or 15.5)
        cm2 = float(r['class_midterm2'] or 15.0)
        ct2 = float(r['class_term2'] or 16.0)

        student_avg = round((m1 + t1 + m2 + t2) / 4.0, 2)
        class_avg = round((cm1 + ct1 + cm2 + ct2) / 4.0, 2)
        diff = round(student_avg - class_avg, 2)

        is_strength = (student_avg >= class_avg) and (student_avg >= 15.0)
        status_label = "ظ†ظ‚ط·ظ‡ ظ‚ظˆطھ" if is_strength else "ظ†ظ‚ط·ظ‡ ط¶ط¹ظپ"
        action_label = "ظپظ‚ط· ظ…ط±ظˆط± ط´ظˆط¯" if is_strength else "ط¨غŒط´طھط± ط®ظˆط§ظ†ط¯ظ‡ ط´ظˆط¯"

        item = {
            'id': r['id'],
            'subject_name': r['subject_name'],
            'midterm1': m1,
            'term1': t1,
            'midterm2': m2,
            'term2': t2,
            'class_midterm1': cm1,
            'class_term1': ct1,
            'class_midterm2': cm2,
            'class_term2': ct2,
            'student_avg': student_avg,
            'class_avg': class_avg,
            'diff': diff,
            'is_strength': is_strength,
            'status_label': status_label,
            'action_label': action_label,
        }
        subjects_analysis.append(item)

        if is_strength:
            strengths.append(item)
            review_only_list.append(item)
        else:
            weaknesses.append(item)
            study_more_list.append(item)

    return render_template(
        'student_smart_analysis.html',
        subjects_analysis=subjects_analysis,
        strengths=strengths,
        weaknesses=weaknesses,
        study_more_list=study_more_list,
        review_only_list=review_only_list,
    )
def _recalculate_exam_grades(conn, exam_id):
    _ensure_exams_and_questions_schema(conn)
    q_rows = conn.execute(
        "SELECT id, correct_option, COALESCE(points, 1.0) AS pts FROM questions WHERE exam_id = ?",
        (exam_id,)
    ).fetchall()
    if not q_rows:
        return

    correct_map = {}
    pts_map = {}
    total_pts = 0.0
    for q in q_rows:
        qid = q['id']
        corr = _normalize_option(q['correct_option'])
        if corr not in ('A', 'B', 'C', 'D'):
            corr = 'A'
        p = float(q['pts'] or 1.0)
        correct_map[qid] = corr
        pts_map[qid] = p
        total_pts += p

    total_q = len(q_rows)
    results = conn.execute(
        "SELECT id, student_id FROM exam_results WHERE exam_id = ?",
        (exam_id,)
    ).fetchall()

    for res in results:
        ans_rows = conn.execute(
            "SELECT id, question_id, selected_option FROM student_answers WHERE result_id = ?",
            (res['id'],)
        ).fetchall()

        c_cnt = 0
        w_cnt = 0
        earned_pts = 0.0
        for a in ans_rows:
            qid = a['question_id']
            if qid not in correct_map:
                continue
            sel = _normalize_option(a['selected_option'])
            is_ok = 1 if (sel == correct_map[qid]) else 0
            conn.execute(
                "UPDATE student_answers SET is_correct = ? WHERE id = ?",
                (is_ok, a['id'])
            )
            if is_ok:
                c_cnt += 1
                earned_pts += pts_map[qid]
            else:
                w_cnt += 1

        auto_score_20 = round((earned_pts / total_pts) * 20.0, 2) if total_pts > 0 else 0.0
        manual_row = conn.execute(
            "SELECT manual_score FROM teacher_student_scores WHERE exam_id = ? AND student_id = ?",
            (exam_id, res['student_id'])
        ).fetchone()
        final_score = manual_row['manual_score'] if (manual_row and manual_row['manual_score'] is not None) else auto_score_20

        conn.execute('''
            UPDATE exam_results
            SET score = ?, correct_count = ?, wrong_count = ?, total_questions = ?
            WHERE id = ?
        ''', (final_score, c_cnt, w_cnt, total_q, res['id']))

def _ensure_post_exam_review_schema(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS grade_objections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            exam_id INTEGER,
            subject_name TEXT NOT NULL,
            current_score REAL DEFAULT 0,
            reason TEXT NOT NULL,
            status TEXT DEFAULT 'ط¯ط± ط§ظ†طھط¸ط§ط± ط¨ط±ط±ط³غŒ',
            teacher_reply TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS exam_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
@app.route('/exam-grades-review', methods=['GET', 'POST'])
@login_required(role=['student', 'teacher', 'principal', 'deputy'])
def exam_grades_and_review():
    conn = get_db()
    _ensure_post_exam_review_schema(conn)

    role = session.get('role')
    user_id = session.get('user_id')
    is_teacher_side = role in ('teacher', 'principal', 'deputy')

    if request.method == 'POST' and is_teacher_side:
        action = (request.form.get('action') or '').strip()

        if action == 'update_post_exam_keys':
            exam_id = _safe_int(request.form.get('exam_id'), 0)
            q_ids = request.form.getlist('question_id[]')
            new_corrs = request.form.getlist('new_correct_option[]')

            if exam_id > 0 and q_ids:
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                updated_n = 0
                for idx, qid_raw in enumerate(q_ids):
                    qid = _safe_int(qid_raw, 0)
                    corr = _normalize_option(new_corrs[idx] if idx < len(new_corrs) else 'A')
                    if qid > 0 and corr in ('A', 'B', 'C', 'D'):
                        conn.execute(
                            "UPDATE questions SET correct_option = ? WHERE id = ? AND exam_id = ?",
                            (corr, qid, exam_id)
                        )
                        conn.execute('''
                            INSERT INTO exam_answer_overrides (exam_id, question_id, correct_option, updated_by, updated_at)
                            VALUES (?, ?, ?, ?, ?)
                            ON CONFLICT(exam_id, question_id) DO UPDATE SET
                                correct_option = excluded.correct_option,
                                updated_by = excluded.updated_by,
                                updated_at = excluded.updated_at
                        ''', (exam_id, qid, corr, user_id, now_str))
                        updated_n += 1

                _recalculate_exam_grades(conn, exam_id)
                conn.commit()
                flash(f"ظ¾ط§ط³ط®â€Œظ‡ط§غŒ طµط­غŒط­ ({updated_n} ط³ط¤ط§ظ„) ط¨ظ‡â€Œط±ظˆط²ط±ط³ط§ظ†غŒ ظˆ ظ†ظ…ط±ط§طھ ط¯ط§ظ†ط´â€Œط¢ظ…ظˆط²ط§ظ† ط¨ط§ط²ظ…ط­ط§ط³ط¨ظ‡ ط´ط¯.", "success")
            conn.close()
            return redirect(url_for('exam_grades_and_review', exam_id=exam_id))

    student_grades = []
    target_student_id = user_id if role == 'student' else _safe_int(request.args.get('student_id'), 0)

    grade_sql = '''
        SELECT er.id AS result_id, er.student_id, er.exam_id, er.score, er.correct_count,
               er.wrong_count, er.total_questions, er.taken_at,
               e.title AS exam_title,
               COALESCE(s.name, 'ط¹ظ…ظˆظ…غŒ') AS subject_name,
               COALESCE(t_user.display_name, c_user.display_name, 'ظ†ط§ظ…ط´ط®طµ') AS teacher_name,
               tss.manual_score, tss.feedback
        FROM exam_results er
        JOIN exams e ON er.exam_id = e.id
        LEFT JOIN subjects s ON e.subject_id = s.id
        LEFT JOIN classes cl ON e.class_id = cl.id
        LEFT JOIN users t_user ON cl.teacher_id = t_user.id
        LEFT JOIN users c_user ON COALESCE(e.creator_id, e.teacher_id) = c_user.id
        LEFT JOIN teacher_student_scores tss ON tss.exam_id = er.exam_id AND tss.student_id = er.student_id
    '''
    params = []
    if role == 'student':
        grade_sql += " WHERE er.student_id = ?"
        params.append(user_id)
    elif target_student_id > 0:
        grade_sql += " WHERE er.student_id = ?"
        params.append(target_student_id)
    grade_sql += " ORDER BY er.taken_at DESC, er.id DESC"

    for row in conn.execute(grade_sql, params).fetchall():
        item = dict(row)
        raw_dt = (item.get('taken_at') or '').strip()
        date_part = raw_dt[:10] if len(raw_dt) >= 10 else raw_dt
        day_name = ''
        try:
            parsed_dt = datetime.strptime(date_part, "%Y-%m-%d")
            day_name = PERSIAN_WEEKDAYS.get(parsed_dt.weekday(), '')
        except Exception:
            day_name = ''
        item['exam_day'] = day_name
        item['exam_date'] = date_part
        item['exam_time'] = raw_dt[11:16] if len(raw_dt) >= 16 else ''
        item['final_grade'] = item['manual_score'] if item['manual_score'] is not None else item['score']
        student_grades.append(item)

    exams_list = conn.execute('''
        SELECT e.id, e.title,
               COALESCE(s.name, 'ط¹ظ…ظˆظ…غŒ') AS subject_name,
               COALESCE(u.display_name, 'ط¯ط¨غŒط±') AS teacher_name
        FROM exams e
        LEFT JOIN subjects s ON e.subject_id = s.id
        LEFT JOIN users u ON COALESCE(e.teacher_id, e.creator_id) = u.id
        ORDER BY e.id DESC
    ''').fetchall()

    selected_exam_id = _safe_int(request.args.get('exam_id'), 0)
    if selected_exam_id <= 0 and exams_list:
        selected_exam_id = exams_list[0]['id']

    selected_exam = None
    exam_questions = []
    if selected_exam_id > 0:
        selected_exam = conn.execute('''
            SELECT e.id, e.title,
                   COALESCE(s.name, 'ط¹ظ…ظˆظ…غŒ') AS subject_name,
                   COALESCE(u.display_name, 'ط¯ط¨غŒط±') AS teacher_name
            FROM exams e
            LEFT JOIN subjects s ON e.subject_id = s.id
            LEFT JOIN users u ON COALESCE(e.teacher_id, e.creator_id) = u.id
            WHERE e.id = ?
        ''', (selected_exam_id,)).fetchone()

        exam_questions = conn.execute('''
            SELECT id, question_text, option_a, option_b, option_c, option_d,
                   correct_option, COALESCE(points, 1.0) AS points
            FROM questions
            WHERE exam_id = ?
            ORDER BY id ASC
        ''', (selected_exam_id,)).fetchall()

    all_students = conn.execute(
        "SELECT id, display_name, username FROM users WHERE role = 'student' ORDER BY display_name ASC"
    ).fetchall()

    conn.close()
    return render_template(
        'student_grades_and_review.html',
        role=role,
        is_teacher_side=is_teacher_side,
        student_grades=student_grades,
        exams_list=exams_list,
        selected_exam=selected_exam,
        exam_questions=exam_questions,
        all_students=all_students,
        target_student_id=target_student_id
    )

def run_error_detective(student_id):
    conn = get_db()
    rows = conn.execute('''
        SELECT q.topic_id, t.topic_name, q.error_category,
               COUNT(sa.id) as total_answered,
               SUM(CASE WHEN sa.is_correct = 0 THEN 1 ELSE 0 END) as wrong_count
        FROM student_answers sa
        JOIN exam_results er ON sa.result_id = er.id
        JOIN questions q ON sa.question_id = q.id
        JOIN topics t ON q.topic_id = t.id
        WHERE er.student_id = ?
        GROUP BY q.topic_id
    ''', (student_id,)).fetchall()

    for r in rows:
        total = r['total_answered'] or 0
        wrong = r['wrong_count'] or 0
        if total > 0:
            weakness_rate = round((wrong / total) * 100, 1)
            pattern_row = conn.execute('''
                SELECT q.error_category, COUNT(*) as cnt
                FROM student_answers sa
                JOIN exam_results er ON sa.result_id = er.id
                JOIN questions q ON sa.question_id = q.id
                WHERE er.student_id = ? AND q.topic_id = ? AND sa.is_correct = 0
                GROUP BY q.error_category
                ORDER BY cnt DESC LIMIT 1
            ''', (student_id, r['topic_id'])).fetchone()

            pattern_text = pattern_row['error_category'] if pattern_row else "ظ†غŒط§ط² ط¨ظ‡ ظ…ط±ظˆط± ظ…ظپط§ظ‡غŒظ… ظ¾ط§غŒظ‡"

            if weakness_rate >= 30:
                conn.execute('''
                    INSERT INTO recommendations (student_id, topic_id, weakness_rate, detected_pattern, status)
                    VALUES (?, ?, ?, ?, 'needs_practice')
                    ON CONFLICT(student_id, topic_id) DO UPDATE SET
                        weakness_rate = excluded.weakness_rate,
                        detected_pattern = excluded.detected_pattern,
                        status = 'needs_practice',
                        updated_at = CURRENT_TIMESTAMP
                ''', (student_id, r['topic_id'], weakness_rate, pattern_text))
            else:
                conn.execute('''
                    UPDATE recommendations
                    SET weakness_rate = ?, status = 'improved', updated_at = CURRENT_TIMESTAMP
                    WHERE student_id = ? AND topic_id = ?
                ''', (weakness_rate, student_id, r['topic_id']))

    conn.commit()
    conn.close()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/auth', methods=['GET', 'POST'])
def auth():
    conn = get_db()
    _ensure_users_schema(conn)
    _ensure_school_management_tables(conn)

    if request.method == 'POST':
        action = (request.form.get('action') or 'login').strip().lower()
        role_norm = lambda v: str(v or '').strip().lower().replace(' ', '_')

        if action == 'register':
            role = role_norm(request.form.get('role') or 'student')
            if role not in ('student', 'teacher', 'deputy', 'vice_principal', 'principal'):
                role = 'student'
            display_name = (request.form.get('display_name') or '').strip()
            username = (request.form.get('username') or '').strip().lower()
            password = request.form.get('password') or ''
            if not display_name or not username or not password:
                conn.close()
                flash("لطفاً نام، نام کاربری و رمز عبور را وارد کنید.", "danger")
                return render_template('auth.html')
            if conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
                conn.close()
                flash("این نام کاربری قبلاً ثبت شده است.", "danger")
                return render_template('auth.html')
            pw_hash = generate_password_hash(password)
            conn.execute(
                "INSERT INTO users (display_name, username, password_hash, role, school_name) VALUES (?, ?, ?, ?, ?)",
                (display_name, username, pw_hash, role, (request.form.get('school_name') or '').strip()),
            )
            conn.commit()
            user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            conn.close()
            session.clear()
            session['user_id'] = user['id']
            session['display_name'] = user['display_name']
            session['username'] = user['username']
            session['role'] = role_norm(user['role'])
            if session['role'] == 'student':
                return redirect(url_for('student_dashboard'))
            if session['role'] in ('vice_principal', 'vice-principal', 'deputy'):
                return redirect('/vice-principal')
            if session['role'] == 'principal':
                return redirect(url_for('principal_panel'))
            return redirect(url_for('teacher_dashboard'))

        username = (request.form.get('username') or '').strip().lower()
        password = request.form.get('password') or ''
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            role = role_norm(user['role'])
            session.clear()
            session['user_id'] = user['id']
            session['display_name'] = user['display_name']
            session['username'] = user['username']
            session['role'] = role
            session['grade_id'] = user['grade_id'] if 'grade_id' in user.keys() and user['grade_id'] is not None else 8

            next_url = session.pop('next_after_login', None)
            if next_url and str(next_url).startswith('/'):
                return redirect(next_url)
            if role == 'student':
                return redirect(url_for('student_dashboard'))
            if role in ('vice_principal', 'vice-principal', 'deputy'):
                return redirect('/vice-principal')
            if role == 'principal':
                return redirect(url_for('principal_panel'))
            return redirect(url_for('teacher_dashboard'))

        flash("نام کاربری یا رمز عبور اشتباه است.", "danger")

    return render_template('auth.html')

@app.route('/vice-principal', methods=['GET'])
@app.route('/deputy', methods=['GET'])
def vice_principal_panel():
    if 'user_id' not in session:
        session['next_after_login'] = request.path
        return redirect('/auth')
    role = str(session.get('role') or '').strip().lower().replace(' ', '_')
    if role not in {'teacher', 'principal', 'vice_principal', 'vice-principal', 'deputy', 'admin', 'staff'}:
        flash("شما مجوز دسترسی به این بخش را ندارید.", "danger")
        return redirect('/')
    conn = get_db()
    try:
        groups_rows = [dict(r) for r in conn.execute("SELECT * FROM groups ORDER BY id DESC").fetchall()]
    except Exception:
        groups_rows = []
    try:
        pv_contacts = [dict(r) for r in conn.execute("SELECT id, display_name, username, role FROM users WHERE id != ? ORDER BY id DESC", (session['user_id'],)).fetchall()]
    except Exception:
        pv_contacts = []
    try:
        grades_rows = [dict(r) for r in conn.execute("SELECT * FROM grades ORDER BY id DESC").fetchall()]
    except Exception:
        grades_rows = []
    conn.close()
    return render_template(
        'vice_principal.html',
        rasa_me_name=session.get('display_name') or 'معاون',
        rasa_groups_list=groups_rows,
        rasa_pv_contacts=pv_contacts,
        rasa_grades=grades_rows,
    )
@app.route('/logout')
def logout():
    session.clear()
    flash("ط¨ط§ ظ…ظˆظپظ‚غŒطھ ط§ط² ط­ط³ط§ط¨ ط®ظˆط¯ ط®ط§ط±ط¬ ط´ط¯غŒط¯.", "info")
    return redirect(url_for('index'))


@app.route('/notifications/read', methods=['POST'])
@login_required(role='student')
def mark_notifications_read():
    conn = get_db()
    _ensure_notification_tables(conn)
    student_id = session['user_id']
    notif_id = (request.form.get('notif_id') or '').strip()
    if notif_id.isdigit():
        conn.execute(
            "UPDATE student_notifications SET is_read = 1 WHERE id = ? AND student_id = ?",
            (int(notif_id), student_id)
        )
    else:
        conn.execute(
            "UPDATE student_notifications SET is_read = 1 WHERE student_id = ?",
            (student_id,)
        )
    conn.commit()
    conn.close()
    flash("ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±ظ‡ط§غŒ ط§ط¹ظ„ط§ظ† ط¨ظ‡â€Œط¹ظ†ظˆط§ظ† ط®ظˆط§ظ†ط¯ظ‡â€Œط´ط¯ظ‡ ط«ط¨طھ ط´ط¯ظ†ط¯.", "success")
    return redirect(request.referrer or url_for('student_dashboard'))


@app.route('/principal', methods=['GET', 'POST'])
@app.route('/school-manager', methods=['GET', 'POST'])
@login_required()
def principal_panel():
    conn = get_db()
    _ensure_group_tables(conn)
    _ensure_school_management_tables(conn)

    user_id = session['user_id']
    role = session.get('role')
    current_user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    if not current_user:
        conn.close()
        session.clear()
        return redirect(url_for('auth'))

    if role == 'student' and not _is_school_admin_or_deputy(conn, user_id, role):
        conn.close()
        flash("ط§غŒظ† ط¨ط®ط´ ظ…ط®طµظˆطµ ظ…ط¯غŒط± ظ…ط¯ط±ط³ظ‡ ظˆ ظ…ط¹ط§ظˆظ†ط§ظ† ط§ط³طھ.", "danger")
        return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'register_principal':
            principal_name = (request.form.get('principal_name') or '').strip()
            principal_username = (request.form.get('principal_username') or '').strip().lower()
            principal_password = (request.form.get('principal_password') or '').strip()
            school_name = (request.form.get('principal_school_name') or (current_user['school_name'] if 'school_name' in current_user.keys() else '') or '').strip()

            existing_p = conn.execute("SELECT id, display_name FROM users WHERE LOWER(username) = ?", (principal_username,)).fetchone() if principal_username else None
            if existing_p:
                conn.execute("UPDATE users SET role = 'principal', school_name = ? WHERE id = ?", (school_name, existing_p['id']))
                if existing_p['id'] == user_id:
                    session['role'] = 'principal'
                conn.commit()
                flash(f"آ«{existing_p['display_name']}آ» ط¨ظ‡ ط¹ظ†ظˆط§ظ† ظ…ط¯غŒط± ظ…ط¯ط±ط³ظ‡ ط«ط¨طھ ط´ط¯.", "success")
            elif principal_name and principal_username and len(principal_password) >= 4:
                try:
                    conn.execute('''
                        INSERT INTO users (display_name, username, password_hash, role, school_name)
                        VALUES (?, ?, ?, 'principal', ?)
                    ''', (principal_name, principal_username, generate_password_hash(principal_password), school_name))
                    conn.commit()
                    flash(f"ظ…ط¯غŒط± ظ…ط¯ط±ط³ظ‡ آ«{principal_name}آ» ط¨ط§ ظ…ظˆظپظ‚غŒطھ ط«ط¨طھ ط´ط¯.", "success")
                except Exception:
                    flash("ظ†ط§ظ… ع©ط§ط±ط¨ط±غŒ ظ…ط¯غŒط± طھع©ط±ط§ط±غŒ ط§ط³طھ.", "danger")
            else:
                flash("ظ†ط§ظ…طŒ ظ†ط§ظ… ع©ط§ط±ط¨ط±غŒ ظˆ ط±ظ…ط² ط¹ط¨ظˆط± (ط­ط¯ط§ظ‚ظ„ غ´ ع©ط§ط±ط§ع©طھط±) ظ…ط¯غŒط± ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "danger")

        elif action == 'register_deputy':
            deputy_name = (request.form.get('deputy_name') or '').strip()
            deputy_username = (request.form.get('deputy_username') or '').strip().lower()
            deputy_password = (request.form.get('deputy_password') or '').strip()
            deputy_title = (request.form.get('deputy_title') or 'ظ…ط¹ط§ظˆظ† ط¢ظ…ظˆط²ط´غŒ').strip()
            school_name = (request.form.get('school_name') or (current_user['school_name'] if 'school_name' in current_user.keys() else '') or '').strip()

            existing = conn.execute("SELECT id, display_name FROM users WHERE LOWER(username) = ?", (deputy_username,)).fetchone() if deputy_username else None

            if existing:
                deputy_id = existing['id']
                conn.execute("UPDATE users SET role = 'deputy', school_name = ?, specialty = ? WHERE id = ?", (school_name, deputy_title, deputy_id))
                conn.execute('''
                    INSERT INTO school_deputies (principal_id, deputy_user_id, deputy_title, school_name)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(principal_id, deputy_user_id) DO UPDATE SET
                        deputy_title = excluded.deputy_title,
                        school_name = excluded.school_name
                ''', (user_id, deputy_id, deputy_title, school_name))
                conn.commit()
                flash(f"آ«{existing['display_name']}آ» ط¨ظ‡ ط¹ظ†ظˆط§ظ† آ«{deputy_title}آ» ط«ط¨طھ ط´ط¯.", "success")
            elif deputy_name and deputy_username and len(deputy_password) >= 4:
                try:
                    cur = conn.cursor()
                    cur.execute('''
                        INSERT INTO users (display_name, username, password_hash, role, school_name, specialty)
                        VALUES (?, ?, ?, 'deputy', ?, ?)
                    ''', (deputy_name, deputy_username, generate_password_hash(deputy_password), school_name, deputy_title))
                    deputy_id = cur.lastrowid
                    cur.execute('''
                        INSERT INTO school_deputies (principal_id, deputy_user_id, deputy_title, school_name)
                        VALUES (?, ?, ?, ?)
                    ''', (user_id, deputy_id, deputy_title, school_name))
                    conn.commit()
                    flash(f"ط­ط³ط§ط¨ ظ…ط¹ط§ظˆظ† آ«{deputy_name}آ» ط¨ط§ ط¹ظ†ظˆط§ظ† آ«{deputy_title}آ» ط§غŒط¬ط§ط¯ ظˆ ط«ط¨طھ ط´ط¯.", "success")
                except Exception:
                    flash("ظ†ط§ظ… ع©ط§ط±ط¨ط±غŒ ظˆط§ط±ط¯ط´ط¯ظ‡ طھع©ط±ط§ط±غŒ ط§ط³طھ.", "danger")
            else:
                flash("ط¨ط±ط§غŒ ط«ط¨طھ ظ…ط¹ط§ظˆظ† ط¬ط¯غŒط¯طŒ ظ†ط§ظ…طŒ ظ†ط§ظ… ع©ط§ط±ط¨ط±غŒ ظˆ ط±ظ…ط² ط¹ط¨ظˆط± (ط­ط¯ط§ظ‚ظ„ غ´ ع©ط§ط±ط§ع©طھط±) ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "danger")

        elif action == 'remove_deputy':
            dep_row_id = _safe_int(request.form.get('deputy_record_id'), 0)
            if dep_row_id > 0:
                conn.execute("DELETE FROM school_deputies WHERE id = ?", (dep_row_id,))
                conn.commit()
                flash("ظ…ط¹ط§ظˆظ† ظ…ظˆط±ط¯ ظ†ط¸ط± ط§ط² ظ„غŒط³طھ ظ…ط¹ط§ظˆظ†ط§ظ† ط­ط°ظپ ط´ط¯.", "success")

        elif action == 'save_class_session':
            day_name = (request.form.get('day_name') or 'ط´ظ†ط¨ظ‡').strip()
            session_date = (request.form.get('session_date') or '1405/09/21').strip()
            class_name = (request.form.get('class_name') or '').strip()
            start_time = (request.form.get('start_time') or '08:00').strip()
            instructor_name = (request.form.get('instructor_name') or '').strip()
            class_id_raw = (request.form.get('class_id') or '').strip()
            group_id_raw = (request.form.get('group_id') or '').strip()

            class_id = _safe_int(class_id_raw, 0) if class_id_raw.isdigit() else None
            group_id = _safe_int(group_id_raw, 0) if group_id_raw.isdigit() else None

            if not class_name or not instructor_name or _parse_hhmm_to_today(start_time, datetime.now()) is None:
                flash("ظ„ط·ظپط§ظ‹ ظ†ط§ظ… ع©ظ„ط§ط³طŒ ظ†ط§ظ… ط¯ط¨غŒط± ظˆ ط³ط§ط¹طھ ظ…ط¹طھط¨ط± (ظ…ط«ظ„ 08:00) ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "danger")
            else:
                conn.execute('''
                    INSERT INTO school_class_sessions
                        (created_by, class_id, group_id, day_name, session_date, class_name, start_time, instructor_name)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (user_id, class_id, group_id, day_name, session_date, class_name, start_time, instructor_name))

                if group_id:
                    conn.execute('''
                        INSERT INTO group_class_schedules (group_id, start_time, updated_at)
                        VALUES (?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(group_id) DO UPDATE SET
                            start_time = excluded.start_time,
                            updated_at = CURRENT_TIMESTAMP
                    ''', (group_id, start_time))
                elif class_id:
                    linked_grps = conn.execute("SELECT id FROM study_groups WHERE class_id = ?", (class_id,)).fetchall()
                    for lg in linked_grps:
                        conn.execute('''
                            INSERT INTO group_class_schedules (group_id, start_time, updated_at)
                            VALUES (?, ?, CURRENT_TIMESTAMP)
                            ON CONFLICT(group_id) DO UPDATE SET
                                start_time = excluded.start_time,
                                updated_at = CURRENT_TIMESTAMP
                        ''', (lg['id'], start_time))

                conn.commit()
                flash(
                    f"ط¨ط±ظ†ط§ظ…ظ‡ ع©ظ„ط§ط³ آ«{day_name} - {session_date} - {class_name} - ط³ط§ط¹طھ {start_time} - {instructor_name}آ» ط«ط¨طھ ط´ط¯.",
                    "success"
                )

        elif action == 'delete_class_session':
            sess_id = _safe_int(request.form.get('session_id'), 0)
            if sess_id > 0:
                conn.execute("DELETE FROM school_class_sessions WHERE id = ?", (sess_id,))
                conn.commit()
                flash("ط¨ط±ظ†ط§ظ…ظ‡ ع©ظ„ط§ط³غŒ ط­ط°ظپ ط´ط¯.", "success")

        elif action == 'add_students':
            class_id_raw = (request.form.get('target_class_id') or '').strip()
            group_id_raw = (request.form.get('target_group_id') or '').strip()
            grade_id = _safe_int(request.form.get('student_grade_id'), 8)
            school_name = (request.form.get('student_school_name') or (current_user['school_name'] if 'school_name' in current_user.keys() else '') or '').strip()

            class_id = _safe_int(class_id_raw, 0) if class_id_raw.isdigit() else None
            group_id = _safe_int(group_id_raw, 0) if group_id_raw.isdigit() else None

            added_count = 0

            selected_existing = request.form.getlist('existing_student_ids')
            for sid_str in selected_existing:
                if sid_str.isdigit():
                    _add_student_to_class_and_groups(conn, int(sid_str), class_id=class_id, group_id=group_id)
                    added_count += 1

            new_name = (request.form.get('new_student_name') or '').strip()
            new_username = (request.form.get('new_student_username') or '').strip().lower()
            new_password = (request.form.get('new_student_password') or '1234').strip()
            if new_name and new_username:
                existing_u = conn.execute("SELECT id FROM users WHERE LOWER(username) = ?", (new_username,)).fetchone()
                if existing_u:
                    _add_student_to_class_and_groups(conn, existing_u['id'], class_id=class_id, group_id=group_id)
                    added_count += 1
                else:
                    try:
                        cur = conn.cursor()
                        cur.execute('''
                            INSERT INTO users (display_name, username, password_hash, role, grade_id, school_name)
                            VALUES (?, ?, ?, 'student', ?, ?)
                        ''', (new_name, new_username, generate_password_hash(new_password if len(new_password) >= 4 else '1234'), grade_id, school_name))
                        _add_student_to_class_and_groups(conn, cur.lastrowid, class_id=class_id, group_id=group_id)
                        added_count += 1
                    except Exception:
                        pass

            bulk_text = (request.form.get('bulk_students_text') or '').strip()
            if bulk_text:
                for raw_line in bulk_text.splitlines():
                    line = raw_line.strip()
                    if not line:
                        continue
                    parts = [p.strip() for p in line.replace('طŒ', ',').split(',')]
                    s_name = parts[0] if len(parts) > 0 else ''
                    s_user = (parts[1].lower() if len(parts) > 1 and parts[1] else '')
                    s_pass = (parts[2] if len(parts) > 2 and len(parts[2]) >= 4 else '1234')

                    if not s_name:
                        continue
                    if not s_user:
                        s_user = f"st_{secrets.token_hex(3)}"

                    ex_user = conn.execute("SELECT id FROM users WHERE LOWER(username) = ?", (s_user,)).fetchone()
                    if ex_user:
                        _add_student_to_class_and_groups(conn, ex_user['id'], class_id=class_id, group_id=group_id)
                        added_count += 1
                    else:
                        try:
                            cur = conn.cursor()
                            cur.execute('''
                                INSERT INTO users (display_name, username, password_hash, role, grade_id, school_name)
                                VALUES (?, ?, ?, 'student', ?, ?)
                            ''', (s_name, s_user, generate_password_hash(s_pass), grade_id, school_name))
                            _add_student_to_class_and_groups(conn, cur.lastrowid, class_id=class_id, group_id=group_id)
                            added_count += 1
                        except Exception:
                            pass

            conn.commit()
            if added_count > 0:
                flash(f"{added_count} ط¯ط§ظ†ط´â€Œط¢ظ…ظˆط² ط¨ط§ ظ…ظˆظپظ‚غŒطھ ط«ط¨طھ ظˆ ط¨ظ‡ ع©ظ„ط§ط³/ع¯ط±ظˆظ‡ ط§ط¶ط§ظپظ‡ ط´ط¯ظ†ط¯.", "success")
            else:
                flash("ط¯ط§ظ†ط´â€Œط¢ظ…ظˆط² ط¬ط¯غŒط¯غŒ ط¨ط±ط§غŒ ط§ظپط²ظˆط¯ظ† ظˆط§ط±ط¯ غŒط§ ط§ظ†طھط®ط§ط¨ ظ†ط´ط¯.", "warning")

        conn.close()
        return redirect(url_for('principal_panel'))

    principals = conn.execute('''
        SELECT id, display_name, username, school_name
        FROM users
        WHERE role = 'principal'
        ORDER BY id DESC
    ''').fetchall()

    deputies = conn.execute('''
        SELECT sd.*, u.display_name, u.username, u.role as system_role
        FROM school_deputies sd
        JOIN users u ON sd.deputy_user_id = u.id
        ORDER BY sd.id DESC
    ''').fetchall()

    class_sessions = conn.execute('''
        SELECT * FROM school_class_sessions
        ORDER BY id DESC
    ''').fetchall()

    classes = conn.execute('''
        SELECT c.*, g.title as grade_title, s.name as subject_name, u.display_name as teacher_name,
               (SELECT COUNT(*) FROM class_members WHERE class_id = c.id) as student_count
        FROM classes c
        LEFT JOIN grades g ON c.grade_id = g.id
        LEFT JOIN subjects s ON c.subject_id = s.id
        LEFT JOIN users u ON c.teacher_id = u.id
        ORDER BY c.id DESC
    ''').fetchall()

    groups = conn.execute('''
        SELECT sg.*, c.name as class_name
        FROM study_groups sg
        LEFT JOIN classes c ON sg.class_id = c.id
        ORDER BY sg.created_at DESC
    ''').fetchall()

    all_students = conn.execute('''
        SELECT u.id, u.display_name, u.username, u.school_name, g.title as grade_title
        FROM users u
        LEFT JOIN grades g ON u.grade_id = g.id
        WHERE u.role = 'student'
        ORDER BY u.display_name ASC
    ''').fetchall()

    grades = conn.execute("SELECT * FROM grades").fetchall()

    conn.close()
    return render_template(
        'principal.html',
        current_user=current_user,
        principals=principals,
        deputies=deputies,
        class_sessions=class_sessions,
        classes=classes,
        groups=groups,
        all_students=all_students,
        grades=grades,
        default_day=PERSIAN_WEEKDAYS.get(datetime.now().weekday(), 'ط´ظ†ط¨ظ‡'),
        default_date='1405/09/21'
    )


@app.route('/student', methods=['GET', 'POST'])
@login_required(role='student')
def student_dashboard():
    conn = get_db()
    _ensure_group_tables(conn)
    _ensure_exams_and_questions_schema(conn)
    _ensure_notification_tables(conn)
    student_id = session['user_id']
    user = conn.execute(
        "SELECT u.*, g.title as grade_title FROM users u LEFT JOIN grades g ON u.grade_id = g.id WHERE u.id = ?",
        (student_id,)
    ).fetchone()

    if request.method == 'POST':
        form_type = request.form.get('form_type')
        if form_type == 'join_class':
            code = request.form.get('class_code', '').strip().upper()
            cls = conn.execute("SELECT * FROM classes WHERE class_code = ?", (code,)).fetchone()
            if cls:
                try:
                    _add_student_to_class_and_groups(conn, student_id, class_id=cls['id'])
                    conn.commit()
                    flash(f"ط¨ط§ ظ…ظˆظپظ‚غŒطھ ط¹ط¶ظˆ ع©ظ„ط§ط³ آ«{cls['name']}آ» ط´ط¯غŒط¯.", "success")
                except Exception:
                    flash("ط´ظ…ط§ ظ‚ط¨ظ„ط§ظ‹ ط¹ط¶ظˆ ط§غŒظ† ع©ظ„ط§ط³ ط´ط¯ظ‡â€Œط§غŒط¯.", "warning")
            else:
                flash("ع©ط¯ ع©ظ„ط§ط³ ظ…ط¹طھط¨ط± ظ†غŒط³طھ.", "danger")
        elif form_type == 'change_grade':
            new_grade = _safe_int(request.form.get('grade_id'), user['grade_id'] or 8)
            conn.execute("UPDATE users SET grade_id = ? WHERE id = ?", (new_grade, student_id))
            conn.commit()
            session['grade_id'] = new_grade
            flash("ظ¾ط§غŒظ‡ طھط­طµغŒظ„غŒ ط´ظ…ط§ ط¨ظ‡â€Œط±ظˆط²ط±ط³ط§ظ†غŒ ط´ط¯.", "success")
            conn.close()
            return redirect(url_for('student_dashboard'))

    selected_grade = request.args.get('grade_id', user['grade_id'] or 8, type=int)
    selected_subject = request.args.get('subject_id', 0, type=int)

    grades = conn.execute("SELECT * FROM grades").fetchall()
    subjects = conn.execute("SELECT * FROM subjects").fetchall()

    query = '''
        SELECT DISTINCT e.*, s.name as subject_name, s.icon as subject_icon, t.topic_name,
               COALESCE((SELECT SUM(COALESCE(q.points, 1.0)) FROM questions q WHERE q.exam_id = e.id), 0) as total_points
        FROM exams e
        JOIN subjects s ON e.subject_id = s.id
        LEFT JOIN topics t ON e.topic_id = t.id
        WHERE COALESCE(e.is_published, 1) = 1 AND e.grade_id = ?
        AND (e.class_id IS NULL OR e.class_id IN (SELECT class_id FROM class_members WHERE student_id = ?))
    '''
    params = [selected_grade, student_id]
    if selected_subject > 0:
        query += " AND e.subject_id = ?"
        params.append(selected_subject)
    exams = conn.execute(query, params).fetchall()

    raw_history = conn.execute('''
        SELECT er.*, e.title as exam_title, e.is_practice, s.name as subject_name,
               tss.manual_score, tss.feedback, tss.scored_at
        FROM exam_results er
        JOIN exams e ON er.exam_id = e.id
        JOIN subjects s ON e.subject_id = s.id
        LEFT JOIN teacher_student_scores tss ON tss.exam_id = er.exam_id AND tss.student_id = er.student_id
        WHERE er.student_id = ?
        ORDER BY er.taken_at ASC
    ''', (student_id,)).fetchall()

    history = []
    for h in raw_history:
        item = dict(h)
        if h['manual_score'] is not None:
            item['score'] = round(float(h['manual_score']), 2)
            item['scored_at'] = h['scored_at'] or ''
            item['is_graded_by_teacher'] = True
        else:
            item['score'] = None
            item['scored_at'] = ''
            item['is_graded_by_teacher'] = False
        history.append(item)

    recommendations = conn.execute('''
        SELECT r.*, t.topic_name, t.chapter_name, t.remedial_tip, s.name as subject_name,
               (SELECT id FROM exams WHERE topic_id = r.topic_id AND is_practice = 1 LIMIT 1) as practice_exam_id
        FROM recommendations r
        JOIN topics t ON r.topic_id = t.id
        JOIN subjects s ON t.subject_id = s.id
        WHERE r.student_id = ?
        ORDER BY r.weakness_rate DESC
    ''', (student_id,)).fetchall()

    recent_mistakes = conn.execute('''
        SELECT q.question_text, q.correct_option, q.explanation, q.error_category,
               COALESCE(q.points, 1.0) as points,
               sa.selected_option, t.topic_name, e.title as exam_title
        FROM student_answers sa
        JOIN exam_results er ON sa.result_id = er.id
        JOIN questions q ON sa.question_id = q.id
        JOIN topics t ON q.topic_id = t.id
        JOIN exams e ON er.exam_id = e.id
        WHERE er.student_id = ? AND sa.is_correct = 0
        ORDER BY er.taken_at DESC LIMIT 10
    ''', (student_id,)).fetchall()

    my_classes = conn.execute('''
        SELECT c.*, u.display_name as teacher_name, s.name as subject_name
        FROM class_members cm
        JOIN classes c ON cm.class_id = c.id
        JOIN users u ON c.teacher_id = u.id
        JOIN subjects s ON c.subject_id = s.id
        WHERE cm.student_id = ?
    ''', (student_id,)).fetchall()

    my_groups = conn.execute('''
        SELECT DISTINCT sg.*
        FROM study_groups sg
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        WHERE sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL
        ORDER BY sg.created_at DESC
    ''', (student_id, student_id)).fetchall()

    student_alerts = _get_student_alerts(conn, student_id)
    unread_notifications_count = sum(1 for a in student_alerts if a.get('id') and not a.get('is_read'))

    conn.close()
    return render_template(
        'student.html',
        user=user,
        grades=grades,
        subjects=subjects,
        exams=exams,
        history=history,
        recommendations=recommendations,
        recent_mistakes=recent_mistakes,
        my_classes=my_classes,
        my_groups=my_groups,
        student_alerts=student_alerts,
        unread_notifications_count=unread_notifications_count,
        selected_grade=selected_grade,
        selected_subject=selected_subject
    )


@app.route('/groups/join', methods=['POST'])
@login_required()
def join_group_form():
    conn = get_db()
    _ensure_group_tables(conn)
    user_id = session['user_id']
    raw_code = (request.form.get('invite_code') or '').strip()

    if not raw_code:
        conn.close()
        flash("ظ„ط·ظپط§ظ‹ ع©ط¯ غŒط§ ظ„غŒظ†ع© ط¯ط¹ظˆطھ ع¯ط±ظˆظ‡ ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "warning")
        return redirect(request.referrer or url_for('student_dashboard'))

    code = _extract_invite_code(raw_code)
    group = conn.execute("SELECT * FROM study_groups WHERE UPPER(invite_code) = ?", (code,)).fetchone()
    if not group:
        conn.close()
        flash("ع©ط¯ غŒط§ ظ„غŒظ†ع© ط¯ط¹ظˆطھ ظ…ط¹طھط¨ط± ظ†غŒط³طھ.", "danger")
        return redirect(request.referrer or url_for('student_dashboard'))

    conn.execute(
        "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
        (group['id'], user_id)
    )
    conn.commit()
    conn.close()
    flash(f"ط¨ط§ ظ…ظˆظپظ‚غŒطھ ظˆط§ط±ط¯ ع¯ط±ظˆظ‡ آ«{group['name']}آ» ط´ط¯غŒط¯.", "success")
    return redirect(url_for('group_chat', group_id=group['id']))


@app.route('/groups/join/<path:invite_code>')
@login_required()
def join_group_by_link(invite_code):
    conn = get_db()
    _ensure_group_tables(conn)
    user_id = session['user_id']
    code = _extract_invite_code(invite_code)
    group = conn.execute("SELECT * FROM study_groups WHERE UPPER(invite_code) = ?", (code,)).fetchone()
    if not group:
        conn.close()
        flash("ظ„غŒظ†ع© ط¯ط¹ظˆطھ ظ†ط§ظ…ط¹طھط¨ط± ط§ط³طھ.", "danger")
        return redirect(url_for('index'))

    conn.execute(
        "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
        (group['id'], user_id)
    )
    conn.commit()
    conn.close()
    flash(f"ط¹ط¶ظˆغŒطھ ط´ظ…ط§ ط¯ط± ع¯ط±ظˆظ‡ آ«{group['name']}آ» ط§ظ†ط¬ط§ظ… ط´ط¯.", "success")
    return redirect(url_for('group_chat', group_id=group['id']))


@app.route('/teacher/groups', methods=['GET', 'POST'])
@login_required(role=['teacher', 'principal', 'deputy'])
def teacher_groups():
    conn = get_db()
    _ensure_group_tables(conn)
    _ensure_school_management_tables(conn)
    teacher_id = session['user_id']
    is_school_manager = _is_school_admin_or_deputy(conn, teacher_id, session.get('role'))

    if request.method == 'POST':
        action = (request.form.get('action') or request.form.get('form_type') or 'create_group').strip()

        if action == 'update_permissions':
            group_id = _safe_int(request.form.get('group_id'), 0)
            grp = conn.execute("SELECT * FROM study_groups WHERE id = ? AND teacher_id = ?", (group_id, teacher_id)).fetchone()
            if grp:
                allow_text = 1 if request.form.get('allow_text') else 0
                allow_image = 1 if request.form.get('allow_image') else 0
                allow_audio = 1 if request.form.get('allow_audio') else 0
                conn.execute('''
                    UPDATE study_groups
                    SET allow_text = ?, allow_image = ?, allow_audio = ?
                    WHERE id = ?
                ''', (allow_text, allow_image, allow_audio, group_id))
                conn.commit()
                flash(f"طھظ†ط¸غŒظ…ط§طھ ط¯ط³طھط±ط³غŒ ع¯ط±ظˆظ‡ آ«{grp['name']}آ» ط°ط®غŒط±ظ‡ ط´ط¯.", "success")

        elif action == 'delete_group':
            group_id = _safe_int(request.form.get('group_id'), 0)
            grp = conn.execute("SELECT * FROM study_groups WHERE id = ? AND teacher_id = ?", (group_id, teacher_id)).fetchone()
            if grp:
                conn.execute("DELETE FROM group_messages WHERE group_id = ?", (group_id,))
                conn.execute("DELETE FROM study_group_members WHERE group_id = ?", (group_id,))
                conn.execute("DELETE FROM study_groups WHERE id = ?", (group_id,))
                conn.commit()
                flash(f"ع¯ط±ظˆظ‡ آ«{grp['name']}آ» ط­ط°ظپ ط´ط¯.", "success")

        else:
            name = (
                request.form.get('name')
                or request.form.get('group_name')
                or request.form.get('title')
                or ''
            ).strip()
            description = (request.form.get('description') or '').strip()
            class_id_raw = (request.form.get('class_id') or '').strip()
            class_id = _safe_int(class_id_raw, 0) if class_id_raw.isdigit() and int(class_id_raw) > 0 else None
            allow_text = 1 if request.form.get('allow_text') else 0
            allow_image = 1 if request.form.get('allow_image') else 0
            allow_audio = 1 if request.form.get('allow_audio') else 0
            start_time = (request.form.get('start_time') or '08:00').strip()

            if not name:
                flash("ظ†ط§ظ… ع¯ط±ظˆظ‡ ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "danger")
            else:
                invite_code = _generate_invite_code()
                cur = conn.cursor()
                cur.execute('''
                    INSERT INTO study_groups (teacher_id, class_id, name, description, invite_code, allow_text, allow_image, allow_audio)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (teacher_id, class_id, name, description, invite_code, allow_text, allow_image, allow_audio))
                group_id = cur.lastrowid

                cur.execute(
                    "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'admin')",
                    (group_id, teacher_id)
                )

                if _parse_hhmm_to_today(start_time, datetime.now()):
                    cur.execute('''
                        INSERT INTO group_class_schedules (group_id, start_time, updated_at)
                        VALUES (?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(group_id) DO UPDATE SET start_time = excluded.start_time, updated_at = CURRENT_TIMESTAMP
                    ''', (group_id, start_time))

                if class_id:
                    members = conn.execute("SELECT student_id FROM class_members WHERE class_id = ?", (class_id,)).fetchall()
                    for m in members:
                        cur.execute(
                            "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
                            (group_id, m['student_id'])
                        )

                conn.commit()
                flash(f"ع¯ط±ظˆظ‡ آ«{name}آ» ط¨ط§ ع©ط¯ ط¯ط¹ظˆطھ {invite_code} ط³ط§ط®طھظ‡ ط´ط¯.", "success")

        conn.close()
        return redirect(url_for('teacher_groups'))

    my_classes = conn.execute('''
        SELECT c.*, g.title as grade_title, s.name as subject_name
        FROM classes c
        JOIN grades g ON c.grade_id = g.id
        JOIN subjects s ON c.subject_id = s.id
        WHERE c.teacher_id = ?
        ORDER BY c.id DESC
    ''', (teacher_id,)).fetchall()

    groups = conn.execute('''
        SELECT sg.*, c.name as class_name,
               COALESCE(gcs.start_time, '08:00') as start_time,
               (SELECT COUNT(*) FROM study_group_members WHERE group_id = sg.id) as member_count,
               (SELECT COUNT(*) FROM group_messages WHERE group_id = sg.id) as message_count
        FROM study_groups sg
        LEFT JOIN classes c ON sg.class_id = c.id
        LEFT JOIN group_class_schedules gcs ON gcs.group_id = sg.id
        WHERE sg.teacher_id = ?
        ORDER BY sg.created_at DESC
    ''', (teacher_id,)).fetchall()

    conn.close()
    return render_template(
        'teacher_groups.html',
        my_classes=my_classes,
        groups=groups,
        is_school_manager=is_school_manager
    )


@app.route('/groups/<int:group_id>', methods=['GET', 'POST'])
@login_required()
def group_chat(group_id):
    conn = get_db()
    _ensure_group_tables(conn)
    _ensure_assignment_tables(conn)
    _ensure_attendance_and_dm_tables(conn)
    _ensure_school_management_tables(conn)
    _ensure_poll_tables(conn)
    _ensure_notification_tables(conn)

    user_id = session['user_id']
    role = session.get('role')
    today_str = datetime.now().strftime("%Y-%m-%d")

    group = conn.execute("SELECT * FROM study_groups WHERE id = ?", (group_id,)).fetchone()
    if not group:
        conn.close()
        flash("ع¯ط±ظˆظ‡ ظ…ظˆط±ط¯ ظ†ط¸ط± غŒط§ظپطھ ظ†ط´ط¯.", "danger")
        return redirect(url_for('index'))

    if not (group['invite_code'] or '').strip():
        new_code = _generate_invite_code()
        conn.execute("UPDATE study_groups SET invite_code = ? WHERE id = ?", (new_code, group_id))
        conn.commit()
        group = conn.execute("SELECT * FROM study_groups WHERE id = ?", (group_id,)).fetchone()

    my_group_role = _get_user_group_role(conn, group, user_id, role)
    if not my_group_role and role == 'student':
        in_cls = conn.execute(
            "SELECT 1 FROM class_members WHERE class_id = ? AND student_id = ?",
            (group['class_id'], user_id)
        ).fetchone() if group['class_id'] else None
        if in_cls:
            conn.execute(
                "INSERT OR IGNORE INTO study_group_members (group_id, user_id, role) VALUES (?, ?, 'member')",
                (group_id, user_id)
            )
            conn.commit()
            my_group_role = 'member'

    if not my_group_role:
        conn.close()
        flash("ط´ظ…ط§ ط¹ط¶ظˆ ط§غŒظ† ع¯ط±ظˆظ‡ ظ†غŒط³طھغŒط¯.", "danger")
        return redirect(url_for('student_dashboard') if role == 'student' else url_for('teacher_dashboard'))

    is_staff = my_group_role in GROUP_STAFF_ROLES
    is_manager = my_group_role in GROUP_MANAGER_ROLES

    if request.method == 'POST':
        action = (request.form.get('action') or 'send_message').strip()

        if action == 'send_sticker' or (action == 'send_message' and (request.form.get('msg_type') or '').strip() == 'sticker'):
            raw_sticker = request.form.get('sticker') or request.form.get('content') or ''
            norm_key = _norm_emoji(raw_sticker)
            chosen_sticker = ALLOWED_STICKER_SET.get(norm_key) or (raw_sticker.strip() if raw_sticker.strip() else None)

            if not chosen_sticker:
                flash("ط§ط³طھغŒع©ط±غŒ ط§ظ†طھط®ط§ط¨ ظ†ط´ط¯ظ‡ ط§ط³طھ.", "warning")
            else:
                conn.execute('''
                    INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
                    VALUES (?, ?, 'sticker', ?, '')
                ''', (group_id, user_id, chosen_sticker))
                conn.commit()
                flash(f"ط§ط³طھغŒع©ط± {chosen_sticker} ط¯ط± ع¯ط±ظˆظ‡ ط§ط±ط³ط§ظ„ ط´ط¯.", "success")

        elif action == 'send_message':
            msg_type = (request.form.get('msg_type') or 'text').strip()
            content = (request.form.get('content') or '').strip()

            if msg_type == 'image':
                if not is_staff and not group['allow_image']:
                    flash("ط§ط±ط³ط§ظ„ ط¹ع©ط³ ط¯ط± ط§غŒظ† ع¯ط±ظˆظ‡ طھظˆط³ط· ظ…ط¹ظ„ظ… ط؛غŒط±ظپط¹ط§ظ„ ط§ط³طھ.", "warning")
                else:
                    media_rel = _save_group_media(request.files.get('image_file'), ALLOWED_IMAGE_EXTS)
                    if not media_rel:
                        flash("ظ„ط·ظپط§ظ‹ غŒع© ظپط§غŒظ„ ط¹ع©ط³ ظ…ط¹طھط¨ط± (PNG, JPG, JPEG, GIF, WEBP) ط§ظ†طھط®ط§ط¨ ع©ظ†غŒط¯.", "danger")
                    else:
                        conn.execute('''
                            INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
                            VALUES (?, ?, 'image', ?, ?)
                        ''', (group_id, user_id, content, media_rel))
                        conn.commit()

            elif msg_type == 'audio':
                if not is_staff and not group['allow_audio']:
                    flash("ط§ط±ط³ط§ظ„ ظپط§غŒظ„ طµظˆطھغŒ ط¯ط± ط§غŒظ† ع¯ط±ظˆظ‡ طھظˆط³ط· ظ…ط¹ظ„ظ… ط؛غŒط±ظپط¹ط§ظ„ ط§ط³طھ.", "warning")
                else:
                    media_rel = _save_group_media(request.files.get('audio_file'), ALLOWED_AUDIO_EXTS)
                    if not media_rel:
                        flash("ظ„ط·ظپط§ظ‹ غŒع© ظپط§غŒظ„ طµظˆطھغŒ ظ…ط¹طھط¨ط± (MP3, WAV, OGG, M4A, WEBM) ط§ظ†طھط®ط§ط¨ ع©ظ†غŒط¯.", "danger")
                    else:
                        conn.execute('''
                            INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
                            VALUES (?, ?, 'audio', ?, ?)
                        ''', (group_id, user_id, content, media_rel))
                        conn.commit()

            else:
                if not is_staff and not group['allow_text']:
                    flash("ط§ط±ط³ط§ظ„ ظ¾غŒط§ظ… ظ…طھظ†غŒ ط¯ط± ط§غŒظ† ع¯ط±ظˆظ‡ طھظˆط³ط· ظ…ط¹ظ„ظ… ط؛غŒط±ظپط¹ط§ظ„ ط§ط³طھ.", "warning")
                elif not content:
                    flash("ظ…طھظ† ظ¾غŒط§ظ… ظ†ظ…غŒâ€Œطھظˆط§ظ†ط¯ ط®ط§ظ„غŒ ط¨ط§ط´ط¯.", "warning")
                else:
                    conn.execute('''
                        INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
                        VALUES (?, ?, 'text', ?, '')
                    ''', (group_id, user_id, content))
                    conn.commit()

        elif action == 'delete_message':
            msg_id = _safe_int(request.form.get('message_id'), 0)
            msg_row = conn.execute("SELECT * FROM group_messages WHERE id = ? AND group_id = ?", (msg_id, group_id)).fetchone()
            if msg_row and (is_staff or msg_row['sender_id'] == user_id):
                if msg_row['media_path']:
                    abs_media = os.path.join(app.root_path, 'static', msg_row['media_path'])
                    if os.path.isfile(abs_media):
                        try:
                            os.remove(abs_media)
                        except OSError:
                            pass
                conn.execute("DELETE FROM group_messages WHERE id = ?", (msg_id,))
                conn.commit()
                flash("ظ¾غŒط§ظ… ط­ط°ظپ ط´ط¯.", "success")
            else:
                flash("ط´ظ…ط§ ط§ط¬ط§ط²ظ‡ ط­ط°ظپ ط§غŒظ† ظ¾غŒط§ظ… ط±ط§ ظ†ط¯ط§ط±غŒط¯.", "danger")

        elif action == 'create_assignment':
            if not is_staff:
                flash("طھظ†ظ‡ط§ ظ…ط¯غŒط±طŒ ظ…ط¹ط§ظˆظ† ظˆ ط¯ط¨غŒط± ع¯ط±ظˆظ‡ ظ…غŒâ€Œطھظˆط§ظ†ظ†ط¯ طھع©ظ„غŒظپ ط§غŒط¬ط§ط¯ ع©ظ†ظ†ط¯.", "danger")
            else:
                title = (request.form.get('assignment_title') or '').strip()
                description = (request.form.get('assignment_description') or '').strip()
                duration_hours = _safe_int(request.form.get('duration_hours'), 24)
                duration_hours = max(1, min(duration_hours, 720))

                if not title:
                    flash("ط¹ظ†ظˆط§ظ† طھع©ظ„غŒظپ ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "danger")
                else:
                    now_dt = datetime.now()
                    due_dt = now_dt + timedelta(hours=duration_hours)
                    due_str = due_dt.strftime("%Y-%m-%d %H:%M:%S")
                    conn.execute('''
                        INSERT INTO group_assignments (group_id, creator_id, title, description, duration_hours, due_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (group_id, user_id, title, description, duration_hours, due_str))
                    conn.execute('''
                        INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
                        VALUES (?, ?, 'text', ?, '')
                    ''', (
                        group_id,
                        user_id,
                        f"طھع©ظ„غŒظپ ط¬ط¯غŒط¯: آ«{title}آ» | ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„: {duration_hours} ط³ط§ط¹طھ (طھط§ {due_dt.strftime('%Y-%m-%d %H:%M')})"
                    ))
                    _notify_group_students(
                        conn,
                        group,
                        notif_type="alarm",
                        category="ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± طھع©ظ„غŒظپ ط¬ط¯غŒط¯",
                        title=f"طھع©ظ„غŒظپ ط¬ط¯غŒط¯ آ«{title}آ» ط¯ط± ع¯ط±ظˆظ‡ آ«{group['name']}آ» ط«ط¨طھ ط´ط¯.",
                        detail=f"ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„: {duration_hours} ط³ط§ط¹طھ طھط§ {due_dt.strftime('%Y-%m-%d %H:%M')}",
                        exclude_user_id=user_id
                    )
                    conn.commit()
                    flash(f"طھع©ظ„غŒظپ آ«{title}آ» ط¨ط§ ظ…ظ‡ظ„طھ {duration_hours} ط³ط§ط¹طھظ‡ ط«ط¨طھ ط´ط¯.", "success")

        elif action == 'submit_assignment':
            assignment_id = _safe_int(request.form.get('assignment_id'), 0)
            note = (request.form.get('submission_note') or '').strip()
            asn = conn.execute("SELECT * FROM group_assignments WHERE id = ? AND group_id = ?", (assignment_id, group_id)).fetchone()
            if not asn:
                flash("طھع©ظ„غŒظپ ظ…ظˆط±ط¯ ظ†ط¸ط± غŒط§ظپطھ ظ†ط´ط¯.", "danger")
            else:
                rem = _format_remaining_time(asn['due_at'])
                if rem['expired']:
                    flash("ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ ط§غŒظ† طھع©ظ„غŒظپ ط¨ظ‡ ظ¾ط§غŒط§ظ† ط±ط³غŒط¯ظ‡ ط§ط³طھ.", "danger")
                else:
                    conn.execute('''
                        INSERT INTO group_assignment_submissions (assignment_id, user_id, note, submitted_at)
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(assignment_id, user_id) DO UPDATE SET
                            note = excluded.note,
                            submitted_at = CURRENT_TIMESTAMP
                    ''', (assignment_id, user_id, note))
                    if role == 'student':
                        _create_alarm_notification(
                            conn,
                            user_id,
                            notif_type="info",
                            category="ط²ظ†ع¯ طھط£غŒغŒط¯ طھط­ظˆغŒظ„ طھع©ظ„غŒظپ",
                            title=f"طھط­ظˆغŒظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¯ط± ع¯ط±ظˆظ‡ آ«{group['name']}آ» ط«ط¨طھ ط´ط¯.",
                            detail=note or "ظ¾ط§ط³ط® ط´ظ…ط§ ط¨ط§ ظ…ظˆظپظ‚غŒطھ ط°ط®غŒط±ظ‡ ط´ط¯.",
                            group_id=group_id
                        )
                    conn.commit()
                    flash(f"طھط­ظˆغŒظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط«ط¨طھ ط´ط¯.", "success")

        elif action == 'create_poll':
            if not is_staff:
                flash("طھظ†ظ‡ط§ ظ…ط¹ظ„ظ… ظˆ ع©ط§ط¯ط± ع¯ط±ظˆظ‡ ظ…غŒâ€Œطھظˆط§ظ†ظ†ط¯ ظ†ط¸ط±ط³ظ†ط¬غŒ ظˆ ط³ط¤ط§ظ„ ط§غŒط¬ط§ط¯ ع©ظ†ظ†ط¯.", "danger")
            else:
                question = (request.form.get('poll_question') or '').strip()
                explanation = (request.form.get('poll_explanation') or '').strip()
                reveal_answer = 1 if request.form.get('reveal_answer') else 0

                raw_options = request.form.getlist('poll_options')
                clean_options = [o.strip() for o in raw_options if o and o.strip()][:10]
                correct_idx = _safe_int(request.form.get('correct_option_index'), 1)

                if not question:
                    flash("ظ…طھظ† ط³ط¤ط§ظ„ غŒط§ ظ†ط¸ط±ط³ظ†ط¬غŒ ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "danger")
                elif len(clean_options) < 2:
                    flash("ط­ط¯ط§ظ‚ظ„ غ² ع¯ط²غŒظ†ظ‡ ط¨ط±ط§غŒ ظ†ط¸ط±ط³ظ†ط¬غŒ ظ„ط§ط²ظ… ط§ط³طھ (ط­ط¯ط§ع©ط«ط± غ±غ° ع¯ط²غŒظ†ظ‡).", "danger")
                else:
                    if not (1 <= correct_idx <= len(clean_options)):
                        correct_idx = 1

                    cur = conn.cursor()
                    cur.execute('''
                        INSERT INTO group_polls (group_id, creator_id, question, explanation, correct_index, reveal_answer, is_open)
                        VALUES (?, ?, ?, ?, ?, ?, 1)
                    ''', (group_id, user_id, question, explanation, correct_idx, reveal_answer))
                    poll_id = cur.lastrowid

                    for idx, opt_text in enumerate(clean_options, start=1):
                        cur.execute('''
                            INSERT INTO group_poll_options (poll_id, option_index, option_text)
                            VALUES (?, ?, ?)
                        ''', (poll_id, idx, opt_text))

                    cur.execute('''
                        INSERT INTO group_messages (group_id, sender_id, msg_type, content, media_path)
                        VALUES (?, ?, 'text', ?, '')
                    ''', (
                        group_id,
                        user_id,
                        f"ط³ط¤ط§ظ„ / ظ†ط¸ط±ط³ظ†ط¬غŒ ط¬ط¯غŒط¯ ط¯ط± ع¯ط±ظˆظ‡: آ«{question}آ» ({len(clean_options)} ع¯ط²غŒظ†ظ‡)"
                    ))
                    _notify_group_students(
                        conn,
                        group,
                        notif_type="alarm",
                        category="ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± ظ†ط¸ط±ط³ظ†ط¬غŒ ع©ظ„ط§ط³غŒ",
                        title=f"ط³ط¤ط§ظ„ / ظ†ط¸ط±ط³ظ†ط¬غŒ ط¬ط¯غŒط¯ ط¯ط± ع¯ط±ظˆظ‡ آ«{group['name']}آ»: {question}",
                        detail=f"طھط¹ط¯ط§ط¯ ع¯ط²غŒظ†ظ‡â€Œظ‡ط§: {len(clean_options)} â€” ظ¾ط§ط³ط® ط®ظˆط¯ ط±ط§ ط«ط¨طھ ع©ظ†غŒط¯.",
                        exclude_user_id=user_id
                    )
                    conn.commit()
                    flash(f"ظ†ط¸ط±ط³ظ†ط¬غŒ ط¨ط§ {len(clean_options)} ع¯ط²غŒظ†ظ‡ ظˆ طھط¹غŒغŒظ† ع¯ط²غŒظ†ظ‡ طµط­غŒط­ ط«ط¨طھ ط´ط¯.", "success")

        elif action == 'vote_poll':
            poll_id = _safe_int(request.form.get('poll_id'), 0)
            chosen_idx = _safe_int(request.form.get('option_index'), 0)

            poll = conn.execute("SELECT * FROM group_polls WHERE id = ? AND group_id = ?", (poll_id, group_id)).fetchone()
            valid_opt = conn.execute(
                "SELECT option_text FROM group_poll_options WHERE poll_id = ? AND option_index = ?",
                (poll_id, chosen_idx)
            ).fetchone()

            if not poll or not valid_opt:
                flash("ع¯ط²غŒظ†ظ‡ غŒط§ ظ†ط¸ط±ط³ظ†ط¬غŒ ظ…ط¹طھط¨ط± ظ†غŒط³طھ.", "danger")
            elif not poll['is_open']:
                flash("ط§غŒظ† ظ†ط¸ط±ط³ظ†ط¬غŒ ط¨ط³طھظ‡ ط´ط¯ظ‡ ط§ط³طھ.", "warning")
            else:
                conn.execute('''
                    INSERT INTO group_poll_votes (poll_id, user_id, option_index, voted_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(poll_id, user_id) DO UPDATE SET
                        option_index = excluded.option_index,
                        voted_at = CURRENT_TIMESTAMP
                ''', (poll_id, user_id, chosen_idx))

                is_right = (chosen_idx == poll['correct_index'])
                if role == 'student':
                    _create_alarm_notification(
                        conn,
                        user_id,
                        notif_type="info" if is_right else "alarm",
                        category="ط²ظ†ع¯ ظ†طھغŒط¬ظ‡ ظ†ط¸ط±ط³ظ†ط¬غŒ",
                        title=f"ظ¾ط§ط³ط® ط´ظ…ط§ ط¨ظ‡ ظ†ط¸ط±ط³ظ†ط¬غŒ آ«{poll['question']}آ» ط«ط¨طھ ط´ط¯ ({'ط¯ط±ط³طھ' if is_right else 'ظ†ط§ط¯ط±ط³طھ'}).",
                        detail=f"ط§ظ†طھط®ط§ط¨ ط´ظ…ط§: ع¯ط²غŒظ†ظ‡ {chosen_idx} | ع¯ط²غŒظ†ظ‡ ط¯ط±ط³طھ ظ…ط¹ظ„ظ…: ع¯ط²غŒظ†ظ‡ {poll['correct_index']}" + (f" â€” {poll['explanation']}" if poll['explanation'] else ""),
                        group_id=group_id
                    )
                conn.commit()
                if is_right:
                    flash("ط¢ظپط±غŒظ†! ع¯ط²غŒظ†ظ‡ طµط­غŒط­ ط±ط§ ط§ظ†طھط®ط§ط¨ ع©ط±ط¯غŒط¯.", "success")
                else:
                    flash("ظ¾ط§ط³ط® ط´ظ…ط§ ط«ط¨طھ ط´ط¯. ع¯ط²غŒظ†ظ‡ ط¯ط±ط³طھ ط±ط§ ط¯ط± ط¨ط®ط´ ظ†ط¸ط±ط³ظ†ط¬غŒ ط¨ط±ط±ط³غŒ ع©ظ†غŒط¯.", "info")

        elif action == 'toggle_reveal_poll':
            if not is_staff:
                flash("طھظ†ظ‡ط§ ظ…ط¹ظ„ظ… ظˆ ع©ط§ط¯ط± ع¯ط±ظˆظ‡ ظ…غŒâ€Œطھظˆط§ظ†ظ†ط¯ ظ†ظ…ط§غŒط´ ط¬ظˆط§ط¨ ط±ط§ طھط؛غŒغŒط± ط¯ظ‡ظ†ط¯.", "danger")
            else:
                poll_id = _safe_int(request.form.get('poll_id'), 0)
                poll = conn.execute("SELECT * FROM group_polls WHERE id = ? AND group_id = ?", (poll_id, group_id)).fetchone()
                if poll:
                    new_val = 0 if poll['reveal_answer'] else 1
                    conn.execute("UPDATE group_polls SET reveal_answer = ? WHERE id = ?", (new_val, poll_id))
                    if new_val == 1:
                        _notify_group_students(
                            conn,
                            group,
                            notif_type="alarm",
                            category="ط²ظ†ع¯ ط§ط¹ظ„ط§ظ… ط¬ظˆط§ط¨ ط¯ط±ط³طھ",
                            title=f"ط¬ظˆط§ط¨ ط¯ط±ط³طھ ظ†ط¸ط±ط³ظ†ط¬غŒ آ«{poll['question']}آ» ط¯ط± ع¯ط±ظˆظ‡ آ«{group['name']}آ» ط§ط¹ظ„ط§ظ… ط´ط¯.",
                            detail=f"ع¯ط²غŒظ†ظ‡ طµط­غŒط­: {poll['correct_index']}" + (f" â€” {poll['explanation']}" if poll['explanation'] else ""),
                            exclude_user_id=user_id
                        )
                    conn.commit()
                    flash("ظˆط¶ط¹غŒطھ ظ†ظ…ط§غŒط´ ط¬ظˆط§ط¨ ط¯ط±ط³طھ ط¨ظ‡â€Œط±ظˆط²ط±ط³ط§ظ†غŒ ط´ط¯.", "success")

        elif action == 'toggle_poll_status':
            if not is_staff:
                flash("طھظ†ظ‡ط§ ظ…ط¹ظ„ظ… ظˆ ع©ط§ط¯ط± ع¯ط±ظˆظ‡ ظ…غŒâ€Œطھظˆط§ظ†ظ†ط¯ ظˆط¶ط¹غŒطھ ظ†ط¸ط±ط³ظ†ط¬غŒ ط±ط§ طھط؛غŒغŒط± ط¯ظ‡ظ†ط¯.", "danger")
            else:
                poll_id = _safe_int(request.form.get('poll_id'), 0)
                poll = conn.execute("SELECT is_open FROM group_polls WHERE id = ? AND group_id = ?", (poll_id, group_id)).fetchone()
                if poll:
                    new_status = 0 if poll['is_open'] else 1
                    conn.execute("UPDATE group_polls SET is_open = ? WHERE id = ?", (new_status, poll_id))
                    conn.commit()
                    flash("ظˆط¶ط¹غŒطھ ط¨ط§ط²/ط¨ط³طھظ‡ ط¨ظˆط¯ظ† ظ†ط¸ط±ط³ظ†ط¬غŒ طھط؛غŒغŒط± ع©ط±ط¯.", "success")

        elif action == 'save_attendance':
            if not is_staff:
                flash("طھظ†ظ‡ط§ ظ…ط¯غŒط±طŒ ظ…ط¹ط§ظˆظ† ظˆ ط¯ط¨غŒط± ع¯ط±ظˆظ‡ ظ…غŒâ€Œطھظˆط§ظ†ظ†ط¯ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ ط«ط¨طھ ع©ظ†ظ†ط¯.", "danger")
            else:
                att_date = (request.form.get('attendance_date') or today_str).strip()
                conn.execute('''
                    INSERT INTO group_attendance (group_id, attendance_date, recorded_by)
                    VALUES (?, ?, ?)
                    ON CONFLICT(group_id, attendance_date) DO UPDATE SET recorded_by = excluded.recorded_by
                ''', (group_id, att_date, user_id))
                att_row = conn.execute(
                    "SELECT id FROM group_attendance WHERE group_id = ? AND attendance_date = ?",
                    (group_id, att_date)
                ).fetchone()

                members = conn.execute(
                    "SELECT user_id FROM study_group_members WHERE group_id = ?",
                    (group_id,)
                ).fetchall()
                status_labels = {'present': 'ط­ط§ط¶ط±', 'absent': 'ط؛ط§غŒط¨', 'late': 'طھط£ط®غŒط±'}
                for m in members:
                    uid = m['user_id']
                    st = request.form.get(f"status_{uid}", "present")
                    if st not in ('present', 'absent', 'late'):
                        st = 'present'
                    conn.execute('''
                        INSERT INTO group_attendance_records (attendance_id, user_id, status)
                        VALUES (?, ?, ?)
                        ON CONFLICT(attendance_id, user_id) DO UPDATE SET status = excluded.status
                    ''', (att_row['id'], uid, st))
                    st_user = conn.execute("SELECT role FROM users WHERE id = ?", (uid,)).fetchone()
                    if st_user and st_user['role'] == 'student':
                        _create_alarm_notification(
                            conn,
                            uid,
                            notif_type="alarm" if st in ('absent', 'late') else "info",
                            category="ط²ظ†ع¯ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨",
                            title=f"ظˆط¶ط¹غŒطھ ط­ط¶ظˆط± ط´ظ…ط§ ط¯ط± ع¯ط±ظˆظ‡ آ«{group['name']}آ» ({att_date}): {status_labels.get(st, st)}",
                            detail="ط«ط¨طھâ€Œط´ط¯ظ‡ طھظˆط³ط· ع©ط§ط¯ط± ع©ظ„ط§ط³",
                            group_id=group_id
                        )

                conn.commit()
                flash(f"ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ طھط§ط±غŒط® {att_date} ط«ط¨طھ ط´ط¯.", "success")

                if request.form.get('send_to_teacher_pv') == '1':
                    _send_report_to_teacher_pv(conn, group, user_id, att_date)
                    flash("ع¯ط²ط§ط±ط´ ط؛ط§غŒط¨غŒظ† ظˆ ط§ط±ط³ط§ظ„â€Œع©ظ†ظ†ط¯ع¯ط§ظ† طھع©ط§ظ„غŒظپ ط¨ظ‡ ظ¾غŒâ€ŒظˆغŒ ظ…ط¹ظ„ظ… ط§ط±ط³ط§ظ„ ط´ط¯.", "info")

        elif action == 'send_report_pv':
            if not is_staff:
                flash("طھظ†ظ‡ط§ ظ…ط¯غŒط±طŒ ظ…ط¹ط§ظˆظ† ظˆ ط¯ط¨غŒط± ع¯ط±ظˆظ‡ ظ…غŒâ€Œطھظˆط§ظ†ظ†ط¯ ع¯ط²ط§ط±ط´ ط±ط§ ط¨ظ‡ ظ¾غŒâ€ŒظˆغŒ ظ…ط¹ظ„ظ… ط¨ظپط±ط³طھظ†ط¯.", "danger")
            else:
                rep_date = (request.form.get('report_date') or today_str).strip()
                _send_report_to_teacher_pv(conn, group, user_id, rep_date)
                flash("ع¯ط²ط§ط±ط´ ط؛ط§غŒط¨غŒظ† ظˆ ط§ط±ط³ط§ظ„â€Œع©ظ†ظ†ط¯ع¯ط§ظ† طھع©ط§ظ„غŒظپ ط¨ظ‡ ظ¾غŒâ€ŒظˆغŒ ظ…ط¹ظ„ظ… ط§ط±ط³ط§ظ„ ط´ط¯.", "success")

        elif action == 'set_member_role':
            if not is_manager:
                flash("طھظ†ظ‡ط§ ظ…ط¯غŒط± ظˆ ظ…ط¹ط§ظˆظ† ع¯ط±ظˆظ‡ ظ…غŒâ€Œطھظˆط§ظ†ظ†ط¯ ظ†ظ‚ط´ ط§ط¹ط¶ط§ ط±ط§ طھط؛غŒغŒط± ط¯ظ‡ظ†ط¯.", "danger")
            else:
                target_uid = _safe_int(request.form.get('target_user_id'), 0)
                new_role = (request.form.get('new_role') or 'member').strip()
                if new_role not in GROUP_ROLES:
                    flash("ظ†ظ‚ط´ ط§ظ†طھط®ط§ط¨â€Œط´ط¯ظ‡ ظ…ط¹طھط¨ط± ظ†غŒط³طھ.", "danger")
                elif target_uid == group['teacher_id'] and new_role != 'admin':
                    flash("ظ†ظ‚ط´ ظ…ط¯غŒط± ط§طµظ„غŒ ع¯ط±ظˆظ‡ ظ‚ط§ط¨ظ„ طھط؛غŒغŒط± ظ†غŒط³طھ.", "warning")
                else:
                    conn.execute('''
                        INSERT INTO study_group_members (group_id, user_id, role)
                        VALUES (?, ?, ?)
                        ON CONFLICT(group_id, user_id) DO UPDATE SET role = excluded.role
                    ''', (group_id, target_uid, new_role))
                    conn.commit()
                    flash("ظ†ظ‚ط´ ط¹ط¶ظˆ ط¯ط± ع¯ط±ظˆظ‡ ط¨ظ‡â€Œط±ظˆط²ط±ط³ط§ظ†غŒ ط´ط¯.", "success")

        conn.close()
        return redirect(url_for('group_chat', group_id=group_id))

    messages = conn.execute('''
        SELECT gm.*, u.display_name as sender_name, u.role as sender_role,
               COALESCE(sgm.role, 'member') as group_role
        FROM group_messages gm
        JOIN users u ON gm.sender_id = u.id
        LEFT JOIN study_group_members sgm ON sgm.group_id = gm.group_id AND sgm.user_id = gm.sender_id
        WHERE gm.group_id = ?
        ORDER BY gm.created_at ASC, gm.id ASC
    ''', (group_id,)).fetchall()

    members = conn.execute('''
        SELECT u.id, u.display_name, u.username, u.role as system_role,
               COALESCE(sgm.role, 'member') as group_role
        FROM study_group_members sgm
        JOIN users u ON sgm.user_id = u.id
        WHERE sgm.group_id = ?
        ORDER BY u.display_name ASC
    ''', (group_id,)).fetchall()

    assignments = _get_group_assignments_data(conn, group_id, user_id)
    polls = _get_group_polls_data(conn, group_id, user_id, is_staff)
    _, absent_today, submitters_today = _build_daily_report_text(conn, group, today_str)

    att_row = conn.execute(
        "SELECT id FROM group_attendance WHERE group_id = ? AND attendance_date = ?",
        (group_id, today_str)
    ).fetchone()
    attendance_map = {}
    if att_row:
        recs = conn.execute(
            "SELECT user_id, status FROM group_attendance_records WHERE attendance_id = ?",
            (att_row['id'],)
        ).fetchall()
        attendance_map = {r['user_id']: r['status'] for r in recs}

    sched_row = conn.execute(
        "SELECT start_time FROM group_class_schedules WHERE group_id = ?",
        (group_id,)
    ).fetchone()
    group_start_time = sched_row['start_time'] if sched_row else '08:00'

    student_alerts = _get_student_alerts(conn, user_id) if role == 'student' else []

    conn.close()
    return render_template(
        'group_chat.html',
        group=group,
        messages=messages,
        members=members,
        assignments=assignments,
        polls=polls,
        absent_today=absent_today,
        submitters_today=submitters_today,
        attendance_map=attendance_map,
        today_str=today_str,
        group_start_time=group_start_time,
        student_alerts=student_alerts,
        stickers=GROUP_STICKERS,
        group_roles=GROUP_ROLES,
        my_group_role=my_group_role,
        is_staff=is_staff,
        is_manager=is_manager
    )


@app.route('/teacher/exams/new', methods=['GET', 'POST'])
@login_required(role=['teacher', 'principal', 'deputy'])
def create_exam():
    conn = get_db()
    _ensure_exams_and_questions_schema(conn)
    _ensure_group_tables(conn)
    _ensure_poll_tables(conn)
    _ensure_notification_tables(conn)
    teacher_id = session['user_id']

    grades = conn.execute("SELECT * FROM grades").fetchall()
    subjects = conn.execute("SELECT * FROM subjects").fetchall()
    topics = conn.execute("SELECT * FROM topics").fetchall()
    my_classes = conn.execute("SELECT * FROM classes WHERE teacher_id = ?", (teacher_id,)).fetchall()
    my_groups = conn.execute("SELECT * FROM study_groups WHERE teacher_id = ? ORDER BY id DESC", (teacher_id,)).fetchall()
    students = conn.execute("SELECT id, display_name, username FROM users WHERE role = 'student' ORDER BY display_name ASC").fetchall()

    if request.method == 'POST':
        form_type = (request.form.get('form_type') or 'create_exam_full').strip()

        if form_type == 'save_final_score':
            target_exam_id = _safe_int(request.form.get('target_exam_id'), 0)
            target_student_id = _safe_int(request.form.get('target_student_id'), 0)
            final_score = _safe_float(request.form.get('final_score'), default=-1.0, min_val=0.0, max_val=20.0)

            if target_exam_id > 0 and target_student_id > 0 and final_score >= 0:
                final_score = round(final_score, 2)
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                conn.execute('''
                    INSERT INTO teacher_student_scores (exam_id, student_id, teacher_id, manual_score, feedback, scored_at, updated_at)
                    VALUES (?, ?, ?, ?, '', ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(exam_id, student_id) DO UPDATE SET
                        teacher_id = excluded.teacher_id,
                        manual_score = excluded.manual_score,
                        scored_at = excluded.scored_at,
                        updated_at = CURRENT_TIMESTAMP
                ''', (target_exam_id, target_student_id, teacher_id, final_score, now_str))

                ex_res = conn.execute(
                    "SELECT id FROM exam_results WHERE exam_id = ? AND student_id = ? ORDER BY id DESC LIMIT 1",
                    (target_exam_id, target_student_id)
                ).fetchone()
                if ex_res:
                    conn.execute("UPDATE exam_results SET score = ? WHERE id = ?", (final_score, ex_res['id']))
                else:
                    q_cnt = conn.execute("SELECT COUNT(*) as c FROM questions WHERE exam_id = ?", (target_exam_id,)).fetchone()['c'] or 0
                    conn.execute('''
                        INSERT INTO exam_results (student_id, exam_id, score, correct_count, wrong_count, total_questions)
                        VALUES (?, ?, ?, 0, 0, ?)
                    ''', (target_student_id, target_exam_id, final_score, q_cnt))

                ex_row = conn.execute("SELECT title FROM exams WHERE id = ?", (target_exam_id,)).fetchone()
                ex_title = ex_row['title'] if ex_row else f"ط¢ط²ظ…ظˆظ† {target_exam_id}"
                _create_alarm_notification(
                    conn,
                    target_student_id,
                    notif_type="alarm",
                    category="ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± ط«ط¨طھ ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ",
                    title=f"ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ آ«{final_score} ط§ط² غ²غ°آ» ط¨ط±ط§غŒ ط¢ط²ظ…ظˆظ† آ«{ex_title}آ» ط«ط¨طھ ط´ط¯.",
                    detail=f"ط²ظ…ط§ظ† ط«ط¨طھ: {now_str[:16]}",
                    group_id=None
                )
                conn.commit()
                flash(f"ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ {final_score} ط§ط² غ²غ° ط«ط¨طھ ط´ط¯.", "success")
            else:
                flash("ظ„ط·ظپط§ظ‹ ط¢ط²ظ…ظˆظ†طŒ ط¯ط§ظ†ط´â€Œط¢ظ…ظˆط² ظˆ ظ†ظ…ط±ظ‡ ظ…ط¹طھط¨ط± (غ° طھط§ غ²غ°) ط§ظ†طھط®ط§ط¨ ع©ظ†غŒط¯.", "danger")

            conn.close()
            return redirect(url_for('create_exam'))

        title = (request.form.get('title') or '').strip()
        if not title:
            title = f"ط¢ط²ظ…ظˆظ† ط¬ط¯غŒط¯ {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        default_grade = grades[0]['id'] if grades else 8
        default_subject = subjects[0]['id'] if subjects else 1

        grade_id = _safe_int(request.form.get('grade_id'), default_grade)
        subject_id = _safe_int(request.form.get('subject_id'), default_subject)

        topic_title = (request.form.get('topic_title') or '').strip()
        topic_raw = (request.form.get('topic_id') or '').strip()
        topic_id = _safe_int(topic_raw, 0) if topic_raw and topic_raw != '0' else None
        if topic_title and not topic_id:
            existing_t = conn.execute("SELECT id FROM topics WHERE topic_name = ?", (topic_title,)).fetchone()
            if existing_t:
                topic_id = existing_t['id']
            else:
                t_cur = conn.cursor()
                t_cur.execute(
                    "INSERT INTO topics (subject_id, grade_id, chapter_name, topic_name, remedial_tip) VALUES (?, ?, 'ط¹ظ…ظˆظ…غŒ', ?, 'ظ…ط±ظˆط± ظ…ظپط§ظ‡غŒظ… ع©ظ„غŒط¯غŒ ظ…ط¨ط­ط«')",
                    (subject_id, grade_id, topic_title)
                )
                topic_id = t_cur.lastrowid

        class_raw = (request.form.get('class_id') or '').strip()
        class_id = _safe_int(class_raw, 0) if class_raw and class_raw != '0' else None
        is_practice = 1 if request.form.get('is_practice') else 0

        cur = conn.cursor()
        exam_cols = {row['name'] for row in conn.execute("PRAGMA table_info(exams)").fetchall()}
        if 'teacher_id' in exam_cols:
            cur.execute('''
                INSERT INTO exams (teacher_id, creator_id, class_id, grade_id, subject_id, topic_id, title, is_practice, is_published)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            ''', (teacher_id, teacher_id, class_id, grade_id, subject_id, topic_id, title, is_practice))
        else:
            cur.execute('''
                INSERT INTO exams (creator_id, class_id, grade_id, subject_id, topic_id, title, is_practice, is_published)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            ''', (teacher_id, class_id, grade_id, subject_id, topic_id, title, is_practice))
        exam_id = cur.lastrowid

        q_texts = request.form.getlist('q_text[]')
        q_opt1s = request.form.getlist('q_opt1[]')
        q_opt2s = request.form.getlist('q_opt2[]')
        q_opt3s = request.form.getlist('q_opt3[]')
        q_opt4s = request.form.getlist('q_opt4[]')
        q_corrects = request.form.getlist('q_correct[]')
        q_points_list = request.form.getlist('q_points[]')

        fallback_topic_id = topic_id
        if not fallback_topic_id:
            ft = conn.execute("SELECT id FROM topics WHERE subject_id = ? LIMIT 1", (subject_id,)).fetchone()
            fallback_topic_id = ft['id'] if ft else 1

        saved_q_count = 0
        for idx, qt in enumerate(q_texts):
            q_txt = (qt or '').strip()
            o1 = (q_opt1s[idx] if idx < len(q_opt1s) else '').strip()
            o2 = (q_opt2s[idx] if idx < len(q_opt2s) else '').strip()
            o3 = (q_opt3s[idx] if idx < len(q_opt3s) else '').strip()
            o4 = (q_opt4s[idx] if idx < len(q_opt4s) else '').strip()
            corr = _normalize_option(q_corrects[idx] if idx < len(q_corrects) else 'A')
            if corr not in ('A', 'B', 'C', 'D'):
                corr = 'A'
            pts = _safe_float(q_points_list[idx] if idx < len(q_points_list) else 1.0, default=1.0, min_val=0.25, max_val=100.0)

            if q_txt and (o1 or o2 or o3 or o4):
                cur.execute('''
                    INSERT INTO questions (exam_id, topic_id, question_text, option_a, option_b, option_c, option_d, correct_option, error_category, explanation, points)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ط¨غŒâ€Œط¯ظ‚طھغŒ ظ…ط­ط§ط³ط¨ط§طھغŒ', '', ?)
                ''', (
                    exam_id,
                    fallback_topic_id,
                    q_txt,
                    o1 or 'ع¯ط²غŒظ†ظ‡ غ±',
                    o2 or 'ع¯ط²غŒظ†ظ‡ غ²',
                    o3 or 'ع¯ط²غŒظ†ظ‡ غ³',
                    o4 or 'ع¯ط²غŒظ†ظ‡ غ´',
                    corr,
                    pts
                ))
                saved_q_count += 1

        poll_q = (request.form.get('poll_question') or '').strip()
        poll_grp_raw = (request.form.get('poll_group_id') or '').strip()
        poll_grp_id = _safe_int(poll_grp_raw, 0) if poll_grp_raw.isdigit() else (my_groups[0]['id'] if my_groups else 0)
        if poll_q and poll_grp_id > 0:
            clean_opts = [o.strip() for o in request.form.getlist('poll_options') if o and o.strip()][:10]
            if len(clean_opts) >= 2:
                c_idx = _safe_int(request.form.get('poll_correct_index'), 1)
                if not (1 <= c_idx <= len(clean_opts)):
                    c_idx = 1
                rev = 1 if request.form.get('poll_reveal_answer') else 0
                cur.execute('''
                    INSERT INTO group_polls (group_id, creator_id, question, explanation, correct_index, reveal_answer, is_open)
                    VALUES (?, ?, ?, '', ?, ?, 1)
                ''', (poll_grp_id, teacher_id, poll_q, c_idx, rev))
                p_id = cur.lastrowid
                for o_i, o_txt in enumerate(clean_opts, start=1):
                    cur.execute(
                        "INSERT INTO group_poll_options (poll_id, option_index, option_text) VALUES (?, ?, ?)",
                        (p_id, o_i, o_txt)
                    )

        conn.commit()
        conn.close()
        flash(f"ط¢ط²ظ…ظˆظ† آ«{title}آ» ط¨ط§ {saved_q_count} ط³ط¤ط§ظ„ ظˆ ط¨ط§ط±ظ…â€Œظ‡ط§غŒ طھط¹غŒغŒظ†â€Œط´ط¯ظ‡ ط°ط®غŒط±ظ‡ ط´ط¯.", "success")
        return redirect(url_for('edit_exam_questions', exam_id=exam_id))

    recent_exams = conn.execute(
        "SELECT id, title FROM exams WHERE creator_id = ? ORDER BY id DESC LIMIT 20",
        (teacher_id,)
    ).fetchall()

    raw_subs = conn.execute('''
        SELECT er.id as result_id, er.student_id, er.exam_id, er.correct_count, er.total_questions,
               u.display_name as student_name, e.title as exam_title, tss.manual_score
        FROM exam_results er
        JOIN users u ON er.student_id = u.id
        JOIN exams e ON er.exam_id = e.id
        LEFT JOIN teacher_student_scores tss ON tss.exam_id = er.exam_id AND tss.student_id = er.student_id
        WHERE e.creator_id = ?
        ORDER BY er.taken_at DESC LIMIT 15
    ''', (teacher_id,)).fetchall()

    recent_submissions = []
    for s_row in raw_subs:
        ans_rows = conn.execute('''
            SELECT sa.selected_option, sa.is_correct, q.question_text, q.correct_option
            FROM student_answers sa
            JOIN questions q ON sa.question_id = q.id
            WHERE sa.result_id = ?
            ORDER BY q.id ASC
        ''', (s_row['result_id'],)).fetchall()
        item = dict(s_row)
        item['answers'] = [dict(a) for a in ans_rows]
        recent_submissions.append(item)

    conn.close()
    return render_template(
        'create_exam.html',
        grades=grades,
        subjects=subjects,
        topics=topics,
        my_classes=my_classes,
        my_groups=my_groups,
        students=students,
        recent_exams=recent_exams,
        recent_submissions=recent_submissions
    )
@app.route('/teacher/exams/<int:exam_id>/questions', methods=['GET', 'POST'])
@login_required(role=['teacher', 'principal', 'deputy'])
def edit_exam_questions(exam_id):
    conn = get_db()
    _ensure_exams_and_questions_schema(conn)
    _ensure_notification_tables(conn)
    teacher_id = session['user_id']

    exam = conn.execute('''
        SELECT e.*, s.name as subject_name
        FROM exams e
        LEFT JOIN subjects s ON e.subject_id = s.id
        WHERE e.id = ?
    ''', (exam_id,)).fetchone()
    if not exam:
        conn.close()
        flash("ط¢ط²ظ…ظˆظ† غŒط§ظپطھ ظ†ط´ط¯.", "danger")
        return redirect(url_for('teacher_dashboard'))

    exam_title = (exam['title'] or '').strip()
    if not exam_title:
        exam_title = f"ط¢ط²ظ…ظˆظ† ط´ظ…ط§ط±ظ‡ {exam_id}"
        conn.execute("UPDATE exams SET title = ? WHERE id = ?", (exam_title, exam_id))
        conn.commit()

    subject_id = _safe_int(exam['subject_id'], 1)
    subject_name = exam['subject_name'] or "ط¹ظ…ظˆظ…غŒ"

    if request.method == 'POST':
        action = (request.form.get('action') or 'add_single').strip()

        if action == 'update_question':
            qid = _safe_int(request.form.get('question_id'), 0)
            q_text = (request.form.get('question_text') or '').strip()
            opt_a = (request.form.get('option_a') or '').strip()
            opt_b = (request.form.get('option_b') or '').strip()
            opt_c = (request.form.get('option_c') or '').strip()
            opt_d = (request.form.get('option_d') or '').strip()
            correct = _normalize_option(request.form.get('correct_option') or 'A')
            if correct not in ('A', 'B', 'C', 'D'):
                correct = 'A'
            pts = _safe_float(request.form.get('points'), default=1.0, min_val=0.25, max_val=100.0)
            explanation = (request.form.get('explanation') or '').strip()

            if qid > 0 and q_text and opt_a and opt_b and opt_c and opt_d:
                conn.execute('''
                    UPDATE questions
                    SET question_text = ?, option_a = ?, option_b = ?, option_c = ?, option_d = ?,
                        correct_option = ?, points = ?, explanation = ?
                    WHERE id = ? AND exam_id = ?
                ''', (q_text, opt_a, opt_b, opt_c, opt_d, correct, pts, explanation, qid, exam_id))
                conn.commit()
                flash("ط³ط¤ط§ظ„ ظˆ ع¯ط²غŒظ†ظ‡ طµط­غŒط­ ط¨ظ‡â€Œط±ظˆط²ط±ط³ط§ظ†غŒ ط´ط¯.", "success")
            else:
                flash("ظ„ط·ظپط§ظ‹ طھظ…ط§ظ… ظپغŒظ„ط¯ظ‡ط§غŒ ط³ط¤ط§ظ„ ظˆ ع¯ط²غŒظ†ظ‡â€Œظ‡ط§ ط±ط§ ع©ط§ظ…ظ„ ع©ظ†غŒط¯.", "danger")
            conn.close()
            return redirect(url_for('edit_exam_questions', exam_id=exam_id))

        elif action == 'delete_question':
            qid = _safe_int(request.form.get('question_id'), 0)
            if qid > 0:
                conn.execute("DELETE FROM questions WHERE id = ? AND exam_id = ?", (qid, exam_id))
                conn.commit()
                flash("ط³ط¤ط§ظ„ ط­ط°ظپ ط´ط¯.", "success")
            conn.close()
            return redirect(url_for('edit_exam_questions', exam_id=exam_id))

        elif action == 'update_question_points':
            qid = _safe_int(request.form.get('question_id'), 0)
            pts = _safe_float(request.form.get('points'), default=1.0, min_val=0.25, max_val=100.0)
            if qid > 0:
                conn.execute("UPDATE questions SET points = ? WHERE id = ? AND exam_id = ?", (pts, qid, exam_id))
                conn.commit()
                flash(f"ط¨ط§ط±ظ… ط³ط¤ط§ظ„ ط¨ظ‡ {pts} ظ†ظ…ط±ظ‡ طھط؛غŒغŒط± غŒط§ظپطھ.", "success")
            conn.close()
            return redirect(url_for('edit_exam_questions', exam_id=exam_id))

        elif action == 'save_student_score':
            student_id = _safe_int(request.form.get('student_id'), 0)
            feedback = (request.form.get('feedback') or '').strip()
            manual_score = _safe_float(request.form.get('manual_score'), default=-1.0, min_val=0.0, max_val=20.0)

            if student_id <= 0 or manual_score < 0:
                flash("ط¯ط§ظ†ط´â€Œط¢ظ…ظˆط² ط±ط§ ط§ظ†طھط®ط§ط¨ ع©ظ†غŒط¯ ظˆ ظ†ظ…ط±ظ‡ ظ…ط¹طھط¨ط± (ط¨غŒظ† غ° طھط§ غ²غ°) ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "danger")
            else:
                manual_score = round(manual_score, 2)
                scored_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                conn.execute('''
                    INSERT INTO teacher_student_scores (exam_id, student_id, teacher_id, manual_score, feedback, scored_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(exam_id, student_id) DO UPDATE SET
                        teacher_id = excluded.teacher_id,
                        manual_score = excluded.manual_score,
                        feedback = excluded.feedback,
                        scored_at = excluded.scored_at,
                        updated_at = CURRENT_TIMESTAMP
                ''', (exam_id, student_id, teacher_id, manual_score, feedback, scored_time_str))

                existing_res = conn.execute(
                    "SELECT id FROM exam_results WHERE exam_id = ? AND student_id = ? ORDER BY id DESC LIMIT 1",
                    (exam_id, student_id)
                ).fetchone()
                if existing_res:
                    conn.execute("UPDATE exam_results SET score = ? WHERE id = ?", (manual_score, existing_res['id']))
                else:
                    q_total = conn.execute("SELECT COUNT(*) as cnt FROM questions WHERE exam_id = ?", (exam_id,)).fetchone()['cnt'] or 0
                    conn.execute('''
                        INSERT INTO exam_results (student_id, exam_id, score, correct_count, wrong_count, total_questions)
                        VALUES (?, ?, ?, 0, 0, ?)
                    ''', (student_id, exam_id, manual_score, q_total))

                detail_parts = [f"ط²ظ…ط§ظ† ط«ط¨طھ: {scored_time_str[:16]}"]
                if feedback:
                    detail_parts.append(f"طھظˆط¶غŒط­ ط¯ط¨غŒط±: {feedback}")

                _create_alarm_notification(
                    conn,
                    student_id,
                    notif_type="alarm",
                    category="ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± ط«ط¨طھ ظ†ظ…ط±ظ‡ طھظˆط³ط· ط¯ط¨غŒط±",
                    title=f"ظ†ظ…ط±ظ‡ آ«{manual_score} ط§ط² غ²غ°آ» ط¨ط±ط§غŒ ط¢ط²ظ…ظˆظ† آ«{exam_title}آ» ({subject_name}) طھظˆط³ط· ط¯ط¨غŒط± ط«ط¨طھ ط´ط¯.",
                    detail=" | ".join(detail_parts),
                    group_id=None
                )
                conn.commit()
                flash(f"ظ†ظ…ط±ظ‡ {manual_score} ط§ط² غ²غ° ط¯ط± ط³ط§ط¹طھ {scored_time_str[:16]} ط«ط¨طھ ظˆ ظ‡ط´ط¯ط§ط± ط¨ط±ط§غŒ ط¯ط§ظ†ط´â€Œط¢ظ…ظˆط² ط§ط±ط³ط§ظ„ ط´ط¯.", "success")

            conn.close()
            return redirect(url_for('edit_exam_questions', exam_id=exam_id))

        elif action == 'add_bulk':
            bulk_text = (request.form.get('bulk_questions') or '').strip()
            default_topic_raw = request.form.get('bulk_topic_id') or exam['topic_id']
            default_topic_id = _safe_int(default_topic_raw, 0) if default_topic_raw and str(default_topic_raw) != '0' else None
            default_err_cat = (request.form.get('bulk_error_category') or 'ط¨غŒâ€Œط¯ظ‚طھغŒ ظ…ط­ط§ط³ط¨ط§طھغŒ').strip()
            default_pts = _safe_float(request.form.get('bulk_points'), default=1.0, min_val=0.25, max_val=100.0)

            added_count = 0
            for raw_line in bulk_text.splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split('|')]
                if len(parts) < 6:
                    continue
                q_text = parts[0]
                opt_a, opt_b, opt_c, opt_d = parts[1], parts[2], parts[3], parts[4]
                correct = _normalize_option(parts[5])
                if correct not in ('A', 'B', 'C', 'D'):
                    correct = 'A'
                err_cat = parts[6] if len(parts) > 6 and parts[6] else default_err_cat
                explanation = parts[7] if len(parts) > 7 and parts[7] else 'ع¯ط²غŒظ†ظ‡ طµط­غŒط­ ظ…ط·ط§ط¨ظ‚ طµظˆط±طھ ط³ط¤ط§ظ„ ط§ظ†طھط®ط§ط¨ ط´ط¯ظ‡ ط§ط³طھ.'
                q_pts = _safe_float(parts[8], default=default_pts, min_val=0.25, max_val=100.0) if len(parts) > 8 and parts[8] else default_pts

                if not default_topic_id:
                    first_topic = conn.execute("SELECT id FROM topics WHERE subject_id = ? LIMIT 1", (subject_id,)).fetchone()
                    default_topic_id = first_topic['id'] if first_topic else 1

                conn.execute('''
                    INSERT INTO questions (exam_id, topic_id, question_text, option_a, option_b, option_c, option_d, correct_option, error_category, explanation, points)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (exam_id, default_topic_id, q_text, opt_a, opt_b, opt_c, opt_d, correct, err_cat, explanation, q_pts))
                added_count += 1

            conn.commit()
            if added_count > 0:
                flash(f"{added_count} ط³ط¤ط§ظ„ ط¨ط§ ط¨ط§ط±ظ… ط¨ظ‡ ط¢ط²ظ…ظˆظ† آ«{exam_title}آ» ط§ط¶ط§ظپظ‡ ط´ط¯.", "success")
            else:
                flash("ظپط±ظ…طھ ط³ط¤ط§ظ„ط§طھ ع¯ط±ظˆظ‡غŒ ط±ط¹ط§غŒطھ ظ†ط´ط¯ظ‡ ط§ط³طھ. ظ‡ط± ط®ط· ط¨ط§غŒط¯ ط­ط¯ط§ظ‚ظ„ غ¶ ط¨ط®ط´ ط¬ط¯ط§ط´ط¯ظ‡ ط¨ط§ | ط¯ط§ط´طھظ‡ ط¨ط§ط´ط¯.", "danger")
            conn.close()
            return redirect(url_for('edit_exam_questions', exam_id=exam_id))

        q_text = (request.form.get('question_text') or '').strip()
        opt_a = (request.form.get('option_a') or '').strip()
        opt_b = (request.form.get('option_b') or '').strip()
        opt_c = (request.form.get('option_c') or '').strip()
        opt_d = (request.form.get('option_d') or '').strip()
        correct = _normalize_option(request.form.get('correct_option') or 'A')
        if correct not in ('A', 'B', 'C', 'D'):
            correct = 'A'

        topic_raw = (request.form.get('topic_id') or '').strip()
        topic_id = _safe_int(topic_raw, 0) if topic_raw and topic_raw != '0' else _safe_int(exam['topic_id'], 0)
        if not topic_id:
            first_topic = conn.execute("SELECT id FROM topics WHERE subject_id = ? LIMIT 1", (subject_id,)).fetchone()
            topic_id = first_topic['id'] if first_topic else 1

        err_cat = (request.form.get('error_category') or 'ط¨غŒâ€Œط¯ظ‚طھغŒ ظ…ط­ط§ط³ط¨ط§طھغŒ').strip()
        explanation = (request.form.get('explanation') or '').strip()
        points = _safe_float(request.form.get('points'), default=1.0, min_val=0.25, max_val=100.0)

        if q_text and opt_a and opt_b and opt_c and opt_d:
            conn.execute('''
                INSERT INTO questions (exam_id, topic_id, question_text, option_a, option_b, option_c, option_d, correct_option, error_category, explanation, points)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (exam_id, topic_id, q_text, opt_a, opt_b, opt_c, opt_d, correct, err_cat, explanation, points))
            conn.commit()
            flash(f"ط³ط¤ط§ظ„ ط¬ط¯غŒط¯ ط¨ط§ ط¨ط§ط±ظ… {points} ط¨ظ‡ ط¢ط²ظ…ظˆظ† آ«{exam_title}آ» ط§ط¶ط§ظپظ‡ ط´ط¯.", "success")
        else:
            flash("طµظˆط±طھ ط³ط¤ط§ظ„ ظˆ ظ‡ط± ع†ظ‡ط§ط± ع¯ط²غŒظ†ظ‡ ط±ط§ طھع©ظ…غŒظ„ ع©ظ†غŒط¯.", "danger")

        conn.close()
        return redirect(url_for('edit_exam_questions', exam_id=exam_id))

    questions = conn.execute('''
        SELECT q.*, t.topic_name, COALESCE(q.points, 1.0) as points
        FROM questions q
        LEFT JOIN topics t ON q.topic_id = t.id
        WHERE q.exam_id = ?
        ORDER BY q.id ASC
    ''', (exam_id,)).fetchall()
    total_points = round(sum(float(q['points'] or 1.0) for q in questions), 2)

    topics = conn.execute("SELECT * FROM topics WHERE subject_id = ?", (subject_id,)).fetchall()

    if exam['class_id']:
        students = conn.execute('''
            SELECT DISTINCT u.id, u.display_name, u.username, tss.manual_score, tss.feedback, tss.scored_at
            FROM class_members cm
            JOIN users u ON cm.student_id = u.id
            LEFT JOIN teacher_student_scores tss ON tss.exam_id = ? AND tss.student_id = u.id
            WHERE cm.class_id = ? AND u.role = 'student'
            ORDER BY u.display_name ASC
        ''', (exam_id, exam['class_id'])).fetchall()
    else:
        students = conn.execute('''
            SELECT DISTINCT u.id, u.display_name, u.username, tss.manual_score, tss.feedback, tss.scored_at
            FROM users u
            LEFT JOIN teacher_student_scores tss ON tss.exam_id = ? AND tss.student_id = u.id
            WHERE u.role = 'student'
            ORDER BY u.display_name ASC
        ''', (exam_id,)).fetchall()

    raw_attempts = conn.execute('''
        SELECT er.id as result_id, er.student_id, er.score, er.correct_count, er.wrong_count,
               er.total_questions, er.taken_at, u.display_name as student_name, u.username,
               tss.manual_score, tss.feedback, tss.scored_at
        FROM exam_results er
        JOIN users u ON er.student_id = u.id
        LEFT JOIN teacher_student_scores tss ON tss.exam_id = er.exam_id AND tss.student_id = er.student_id
        WHERE er.exam_id = ?
        ORDER BY er.taken_at DESC
    ''', (exam_id,)).fetchall()

    student_attempts = []
    for att in raw_attempts:
        ans_rows = conn.execute('''
            SELECT sa.selected_option, sa.is_correct, q.id as question_id, q.question_text,
                   q.option_a, q.option_b, q.option_c, q.option_d, q.correct_option,
                   COALESCE(q.points, 1.0) as points
            FROM student_answers sa
            JOIN questions q ON sa.question_id = q.id
            WHERE sa.result_id = ?
            ORDER BY q.id ASC
        ''', (att['result_id'],)).fetchall()

        earned_pts = sum(float(a['points'] or 1.0) for a in ans_rows if a['is_correct'])
        item = dict(att)
        item['answers'] = [dict(a) for a in ans_rows]
        item['earned_points'] = round(earned_pts, 2)
        item['auto_score_20'] = round((earned_pts / total_points) * 20, 2) if total_points > 0 else 0
        student_attempts.append(item)

    conn.close()
    return render_template(
        'edit_questions.html',
        exam=exam,
        exam_title=exam_title,
        questions=questions,
        total_points=total_points,
        topics=topics,
        students=students,
        student_attempts=student_attempts
    )


@app.route('/exam/<int:exam_id>', methods=['GET', 'POST'])
@login_required(role='student')
def take_exam(exam_id):
    conn = get_db()
    _ensure_exams_and_questions_schema(conn)
    _ensure_notification_tables(conn)
    student_id = session['user_id']
    exam = conn.execute('''
        SELECT e.*, s.name as subject_name, t.topic_name
        FROM exams e
        LEFT JOIN subjects s ON e.subject_id = s.id
        LEFT JOIN topics t ON e.topic_id = t.id
        WHERE e.id = ?
    ''', (exam_id,)).fetchone()

    if not exam:
        conn.close()
        flash("ط¢ط²ظ…ظˆظ† غŒط§ظپطھ ظ†ط´ط¯.", "danger")
        return redirect(url_for('student_dashboard'))

    exam_title = (exam['title'] or '').strip() or f"ط¢ط²ظ…ظˆظ† ط´ظ…ط§ط±ظ‡ {exam_id}"
    subject_name = exam['subject_name'] or "ط¹ظ…ظˆظ…غŒ"

    questions = conn.execute('''
        SELECT q.*, COALESCE(q.points, 1.0) as points
        FROM questions q
        WHERE q.exam_id = ?
        ORDER BY q.id ASC
    ''', (exam_id,)).fetchall()

    if request.method == 'POST':
        total_q = len(questions)
        correct_c = 0
        wrong_c = 0
        earned_points = 0.0
        max_points = sum(float(q['points'] or 1.0) for q in questions)
        details = []

        cur = conn.cursor()
        cur.execute('''
            INSERT INTO exam_results (student_id, exam_id, score, correct_count, wrong_count, total_questions)
            VALUES (?, ?, NULL, 0, 0, ?)
        ''', (student_id, exam_id, total_q))
        result_id = cur.lastrowid

        for q in questions:
            selected = _normalize_option(request.form.get(f"q_{q['id']}", ""))
            is_correct = 1 if selected == _normalize_option(q['correct_option']) else 0
            q_pts = float(q['points'] or 1.0)
            if is_correct:
                correct_c += 1
                earned_points += q_pts
            else:
                wrong_c += 1

            cur.execute('''
                INSERT INTO student_answers (result_id, question_id, selected_option, is_correct)
                VALUES (?, ?, ?, ?)
            ''', (result_id, q['id'], selected or '-', is_correct))

            details.append({
                'question': q,
                'points': q_pts,
                'selected': selected or '-',
                'is_correct': bool(is_correct)
            })

        manual_row = conn.execute(
            "SELECT manual_score, scored_at FROM teacher_student_scores WHERE exam_id = ? AND student_id = ?",
            (exam_id, student_id)
        ).fetchone()

        if manual_row is not None:
            final_score = round(float(manual_row['manual_score']), 2)
            scored_at_display = manual_row['scored_at'] or ""
            _create_alarm_notification(
                conn,
                student_id,
                notif_type="alarm",
                category="ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± ظ†ظ…ط±ظ‡ ط«ط¨طھâ€Œط´ط¯ظ‡",
                title=f"ظ†ظ…ط±ظ‡ ط«ط¨طھâ€Œط´ط¯ظ‡ ط´ظ…ط§ ط¯ط± ط¢ط²ظ…ظˆظ† آ«{exam_title}آ» ({subject_name}): {final_score} ط§ط² غ²غ°",
                detail=f"ط²ظ…ط§ظ† ط«ط¨طھ ظ†ظ…ط±ظ‡: {scored_at_display[:16]} | ظ¾ط§ط³ط® ط¯ط±ط³طھ: {correct_c} ط§ط² {total_q}",
                group_id=None
            )
        else:
            final_score = None
            scored_at_display = None

        cur.execute('''
            UPDATE exam_results SET score = ?, correct_count = ?, wrong_count = ?
            WHERE id = ?
        ''', (final_score, correct_c, wrong_c, result_id))

        conn.commit()
        conn.close()

        run_error_detective(student_id)

        return render_template(
            'exam_result.html',
            exam=exam,
            score=final_score,
            scored_at=scored_at_display,
            is_graded_by_teacher=(final_score is not None),
            earned_points=round(earned_points, 2),
            max_points=round(max_points, 2),
            correct_count=correct_c,
            wrong_count=wrong_c,
            total_questions=total_q,
            details=details
        )

    conn.close()
    return render_template('take_exam.html', exam=exam, questions=questions)

def _ensure_grade_objections_schema(conn):
    conn.execute('''
        CREATE TABLE IF NOT EXISTS grade_objections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            exam_id INTEGER,
            subject_name TEXT NOT NULL,
            current_score REAL DEFAULT 0.0,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'ط¯ط± ط§ظ†طھط¸ط§ط± ط¨ط±ط±ط³غŒ',
            teacher_reply TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()


@app.route('/student/grade-objection', methods=['POST'])
@login_required(role=['student'])
def submit_grade_objection():
    conn = get_db()
    _ensure_grade_objections_schema(conn)
    user_id = session.get('user_id')

    exam_raw = (request.form.get('exam_id') or '').strip()
    exam_id = _safe_int(exam_raw, 0) if exam_raw.isdigit() else None
    if exam_id == 0:
      exam_id = None

    subject_name = (request.form.get('subject_name') or '').strip()
    current_score = _safe_float(request.form.get('current_score'), 0.0, 0.0, 20.0)
    reason = (request.form.get('reason') or '').strip()

    if not subject_name and exam_id:
        ex_row = conn.execute('''
            SELECT e.title, COALESCE(s.name, e.title, 'ط¹ظ…ظˆظ…غŒ') AS subj
            FROM exams e
            LEFT JOIN subjects s ON e.subject_id = s.id
            WHERE e.id = ?
        ''', (exam_id,)).fetchone()
        if ex_row:
            subject_name = ex_row['subj'] or ex_row['title']

    if not subject_name or not reason:
        conn.close()
        flash("ظ„ط·ظپط§ظ‹ ظ†ط§ظ… ط¯ط±ط³/ط¢ط²ظ…ظˆظ† ظˆ ظ…طھظ† ط¯ظ„غŒظ„ ط§ط¹طھط±ط§ط¶ ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "danger")
        return redirect(url_for('student_dashboard'))

    conn.execute('''
        INSERT INTO grade_objections
            (student_id, exam_id, subject_name, current_score, reason, status)
        VALUES (?, ?, ?, ?, ?, 'ط¯ط± ط§ظ†طھط¸ط§ط± ط¨ط±ط±ط³غŒ')
    ''', (user_id, exam_id, subject_name, round(current_score, 2), reason))
    conn.commit()
    conn.close()

    flash(f"ط§ط¹طھط±ط§ط¶ ط¨ظ‡ ظ†ظ…ط±ظ‡ ط¯ط±ط³ آ«{subject_name}آ» ط¨ط§ ظ…ظˆظپظ‚غŒطھ ط«ط¨طھ ط´ط¯.", "success")
    return redirect(url_for('student_dashboard'))

def _get_student_alerts(conn, user_id):
    _ensure_assignment_tables(conn)
    _ensure_group_tables(conn)
    _ensure_school_management_tables(conn)
    _ensure_notification_tables(conn)

    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    today_weekday = str(now.weekday())
    today_fa_day = PERSIAN_WEEKDAYS.get(now.weekday(), '')

    submitted_rows = conn.execute('''
        SELECT ga.id, ga.title, ga.group_id
        FROM group_assignment_submissions gas
        JOIN group_assignments ga ON gas.assignment_id = ga.id
        WHERE gas.user_id = ?
    ''', (user_id,)).fetchall()

    submitted_titles_by_group = {}
    all_submitted_titles = set()
    for sr in submitted_rows:
        t = (sr['title'] or '').strip()
        if t:
            all_submitted_titles.add(t)
            submitted_titles_by_group.setdefault(sr['group_id'], set()).add(t)

    alerts = []

    saved_notifs = conn.execute('''
        SELECT id, notif_type, category, title, detail, group_id, is_read, created_at
        FROM student_notifications
        WHERE student_id = ?
        ORDER BY is_read ASC, id DESC LIMIT 25
    ''', (user_id,)).fetchall()

    for n in saved_notifs:
        cat = n['category'] or "ط²ظ†ع¯ ظ‡ط´ط¯ط§ط±"
        title_str = n['title'] or ''
        is_assignment_alert = ('طھع©ظ„غŒظپ' in cat) or ('طھع©ظ„غŒظپ' in title_str) or ((n['notif_type'] or '') == 'assignment')

        if is_assignment_alert:
            grp_titles = submitted_titles_by_group.get(n['group_id'], set())
            already_done = any(st and st in title_str for st in grp_titles) or any(
                st and st in title_str for st in all_submitted_titles
            )
            if already_done:
                continue

        if "\U0001F514" not in cat:
            cat = f"\U0001F514 {cat}"
        alerts.append({
            "id": n['id'],
            "type": n['notif_type'] or "alarm",
            "category": cat,
            "title": title_str,
            "detail": n['detail'] or (n['created_at'][:16] if n['created_at'] else ""),
            "group_id": n['group_id'],
            "is_read": bool(n['is_read']),
            "play_bell": not bool(n['is_read'])
        })

    assignments = conn.execute('''
        SELECT ga.id, ga.title, ga.due_at, sg.id as group_id, sg.name as group_name,
               CASE WHEN gas.id IS NOT NULL THEN 1 ELSE 0 END as is_submitted
        FROM group_assignments ga
        JOIN study_groups sg ON ga.group_id = sg.id
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN group_assignment_submissions gas ON gas.assignment_id = ga.id AND gas.user_id = ?
        WHERE (sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL)
          AND (date(ga.created_at) = ? OR date(ga.due_at) >= ?)
        ORDER BY ga.due_at ASC
    ''', (user_id, user_id, user_id, today_str, today_str)).fetchall()

    for asn in assignments:
        if asn['is_submitted']:
            continue
        try:
            due_dt = datetime.strptime(asn['due_at'], "%Y-%m-%d %H:%M:%S")
        except Exception:
            continue

        rem_seconds = int((due_dt - now).total_seconds())
        if rem_seconds <= 0:
            alerts.append({
                "type": "danger",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± ظ¾ط§غŒط§ظ† ظ…ظ‡ظ„طھ طھع©ظ„غŒظپ",
                "title": f"ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¯ط± ع¯ط±ظˆظ‡ آ«{asn['group_name']}آ» ط¨ظ‡ ظ¾ط§غŒط§ظ† ط±ط³غŒط¯ظ‡ ط§ط³طھ.",
                "detail": "ط¯ط± طµظˆط±طھ ظ†غŒط§ط² ظˆط¶ط¹غŒطھ طھط­ظˆغŒظ„ ط±ط§ ط¨ط±ط±ط³غŒ ع©ظ†غŒط¯.",
                "group_id": asn['group_id'],
                "play_bell": True
            })
        elif 0 < rem_seconds <= 1800:
            mins = max(1, (rem_seconds + 59) // 60)
            alerts.append({
                "type": "danger",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ظ¾ط§غŒط§ظ†غŒ طھع©ظ„غŒظپ",
                "title": f"طھظ†ظ‡ط§ {mins} ط¯ظ‚غŒظ‚ظ‡ (ع©ظ…طھط± ط§ط² غ³غ° ط¯ظ‚غŒظ‚ظ‡) طھط§ ظ¾ط§غŒط§ظ† ظ…ظ‡ظ„طھ ط§ط±ط³ط§ظ„ طھع©ظ„غŒظپ آ«{asn['title']}آ» ط¨ط§ظ‚غŒ ظ…ط§ظ†ط¯ظ‡ ط§ط³طھ!",
                "detail": f"ع¯ط±ظˆظ‡: {asn['group_name']} | ظ…ظ‡ظ„طھ: {asn['due_at'][:16]}",
                "group_id": asn['group_id'],
                "play_bell": True
            })

    sessions = conn.execute('''
        SELECT DISTINCT scs.id, scs.day_name, scs.session_date, scs.class_name,
               scs.start_time, scs.instructor_name, scs.group_id
        FROM school_class_sessions scs
        LEFT JOIN class_members cm ON scs.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN study_group_members sgm ON scs.group_id = sgm.group_id AND sgm.user_id = ?
        WHERE (cm.student_id IS NOT NULL OR sgm.user_id IS NOT NULL OR scs.class_id IS NULL)
    ''', (user_id, user_id)).fetchall()

    matched_session_groups = set()
    for scs in sessions:
        if scs['day_name'] and today_fa_day and scs['day_name'].strip() != today_fa_day:
            continue
        start_dt = _parse_hhmm_to_today(scs['start_time'], now)
        if not start_dt:
            continue
        diff_seconds = int((start_dt - now).total_seconds())
        summary_line = f"{scs['day_name']} - {scs['session_date']} - {scs['class_name']} - ط³ط§ط¹طھ {scs['start_time']} - {scs['instructor_name']}"
        if 0 < diff_seconds <= 1800:
            mins_to_start = max(1, (diff_seconds + 59) // 60)
            alerts.append({
                "type": "warning",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ط´ط±ظˆط¹ ع©ظ„ط§ط³",
                "title": f"طھط§ ط´ط±ظˆط¹ ع©ظ„ط§ط³ آ«{scs['class_name']}آ» ({scs['instructor_name']}) ظپظ‚ط· {mins_to_start} ط¯ظ‚غŒظ‚ظ‡ ط¨ط§ظ‚غŒ ظ…ط§ظ†ط¯ظ‡ ط§ط³طھ.",
                "detail": summary_line,
                "group_id": scs['group_id'],
                "play_bell": True
            })
            if scs['group_id']:
                matched_session_groups.add(scs['group_id'])
        elif -1800 <= diff_seconds <= 0:
            alerts.append({
                "type": "info",
                "category": "\U0001F514 ط²ظ†ع¯ ط²ظ…ط§ظ† ط­ط¶ظˆط± ط¯ط± ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{scs['class_name']}آ» ط¨ط§ ط­ط¶ظˆط± {scs['instructor_name']} ط¯ط± ط­ط§ظ„ ط¨ط±ع¯ط²ط§ط±غŒ ط§ط³طھ.",
                "detail": summary_line,
                "group_id": scs['group_id'],
                "play_bell": False
            })
            if scs['group_id']:
                matched_session_groups.add(scs['group_id'])

    groups_with_schedule = conn.execute('''
        SELECT DISTINCT sg.id, sg.name,
               COALESCE(gcs.start_time, '08:00') as start_time,
               COALESCE(gcs.days_of_week, '0,1,2,3,4,5,6') as days_of_week
        FROM study_groups sg
        LEFT JOIN study_group_members sgm ON sg.id = sgm.group_id AND sgm.user_id = ?
        LEFT JOIN class_members cm ON sg.class_id = cm.class_id AND cm.student_id = ?
        LEFT JOIN group_class_schedules gcs ON gcs.group_id = sg.id
        WHERE (sgm.user_id IS NOT NULL OR cm.student_id IS NOT NULL)
    ''', (user_id, user_id)).fetchall()

    for grp in groups_with_schedule:
        if grp['id'] in matched_session_groups:
            continue
        active_days = [d.strip() for d in (grp['days_of_week'] or '').split(',') if d.strip()]
        if active_days and today_weekday not in active_days:
            continue

        start_dt = _parse_hhmm_to_today(grp['start_time'], now)
        if not start_dt:
            continue

        diff_seconds = int((start_dt - now).total_seconds())
        if 0 < diff_seconds <= 1800:
            mins_to_start = max(1, (diff_seconds + 59) // 60)
            alerts.append({
                "type": "warning",
                "category": "\U0001F514 ط²ظ†ع¯ ظ‡ط´ط¯ط§ط± غ³غ° ط¯ظ‚غŒظ‚ظ‡ ط´ط±ظˆط¹ ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{grp['name']}آ» طھط§ {mins_to_start} ط¯ظ‚غŒظ‚ظ‡ ط¯غŒع¯ط± (ط³ط§ط¹طھ {grp['start_time']}) ط´ط±ظˆط¹ ظ…غŒâ€Œط´ظˆط¯.",
                "detail": "ط¨ط±ط§غŒ ط­ط¶ظˆط± ط¨ظ‡â€Œظ…ظˆظ‚ط¹ ط¯ط± ع©ظ„ط§ط³ ط¢ظ…ط§ط¯ظ‡ ط´ظˆغŒط¯.",
                "group_id": grp['id'],
                "play_bell": True
            })
        elif -1800 <= diff_seconds <= 0:
            alerts.append({
                "type": "info",
                "category": "\U0001F514 ط²ظ†ع¯ ط²ظ…ط§ظ† ط­ط¶ظˆط± ط¯ط± ع©ظ„ط§ط³",
                "title": f"ع©ظ„ط§ط³ آ«{grp['name']}آ» ط§ط² ط³ط§ط¹طھ {grp['start_time']} ط¢ط؛ط§ط² ط´ط¯ظ‡ ط§ط³طھ.",
                "detail": "ط¨ط±ط§غŒ ط­ط¶ظˆط± ظˆ ط؛غŒط§ط¨ ظˆ ظپط¹ط§ظ„غŒطھ ع©ظ„ط§ط³غŒ ظˆط§ط±ط¯ ع¯ط±ظˆظ‡ ط´ظˆغŒط¯.",
                "group_id": grp['id'],
                "play_bell": False
            })

    return alerts
    
def _get_dm_current_user_id():
    return session.get('user_id') or session.get('id')


@app.route('/pv', methods=['GET'], endpoint='pv_inbox')
def pv_inbox_view():
    user_id = _get_dm_current_user_id()
    if not user_id:
        flash("ظ„ط·ظپط§ظ‹ ط§ط¨طھط¯ط§ ظˆط§ط±ط¯ ط­ط³ط§ط¨ ع©ط§ط±ط¨ط±غŒ ط®ظˆط¯ ط´ظˆغŒط¯.", "warning")
        return redirect(url_for('auth'))

    target_id_raw = (request.args.get('user_id') or '').strip()
    target_user_id = int(target_id_raw) if target_id_raw.isdigit() else None

    conn = get_db()
    _ensure_direct_messages_schema(conn)

    users = conn.execute('''
        SELECT id, display_name AS full_name, display_name, role
        FROM users
        WHERE id != ?
        ORDER BY display_name ASC, id ASC
    ''', (user_id,)).fetchall()

    conversations = conn.execute('''
        SELECT
            u.id AS partner_id,
            u.display_name AS full_name,
            u.display_name,
            u.role,
            (
                SELECT dm2.message_text
                FROM direct_messages dm2
                WHERE (dm2.sender_id = ? AND dm2.recipient_id = u.id)
                   OR (dm2.sender_id = u.id AND dm2.recipient_id = ?)
                ORDER BY dm2.id DESC
                LIMIT 1
            ) AS last_message,
            (
                SELECT dm2.created_at
                FROM direct_messages dm2
                WHERE (dm2.sender_id = ? AND dm2.recipient_id = u.id)
                   OR (dm2.sender_id = u.id AND dm2.recipient_id = ?)
                ORDER BY dm2.id DESC
                LIMIT 1
            ) AS last_time,
            (
                SELECT COUNT(*)
                FROM direct_messages dm3
                WHERE dm3.sender_id = u.id
                  AND dm3.recipient_id = ?
                  AND dm3.is_read = 0
            ) AS unread_count
        FROM users u
        WHERE u.id != ?
          AND EXISTS (
              SELECT 1 FROM direct_messages dm
              WHERE (dm.sender_id = ? AND dm.recipient_id = u.id)
                 OR (dm.sender_id = u.id AND dm.recipient_id = ?)
          )
        ORDER BY last_time DESC, u.display_name ASC
    ''', (user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id)).fetchall()

    active_partner = None
    messages = []

    if target_user_id and target_user_id != user_id:
        active_partner = conn.execute('''
            SELECT id, display_name AS full_name, display_name, role
            FROM users
            WHERE id = ?
        ''', (target_user_id,)).fetchone()

        if active_partner:
            conn.execute('''
                UPDATE direct_messages
                SET is_read = 1
                WHERE sender_id = ? AND recipient_id = ? AND is_read = 0
            ''', (target_user_id, user_id))
            conn.commit()

            messages = conn.execute('''
                SELECT id, sender_id, recipient_id, message_text, is_read, created_at
                FROM direct_messages
                WHERE (sender_id = ? AND recipient_id = ?)
                   OR (sender_id = ? AND recipient_id = ?)
                ORDER BY id ASC
            ''', (user_id, target_user_id, target_user_id, user_id)).fetchall()

    conn.close()

    return render_template(
        'pv.html',
        current_user_id=user_id,
        users=users,
        conversations=conversations,
        active_partner=active_partner,
        messages=messages,
    )


@app.route('/pv/send', methods=['POST'], endpoint='pv_send_message')
def pv_send_view():
    user_id = _get_dm_current_user_id()
    if not user_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
            return jsonify({"ok": False, "error": "ط§ط¨طھط¯ط§ ظˆط§ط±ط¯ ط´ظˆغŒط¯."}), 401
        flash("ظ„ط·ظپط§ظ‹ ط§ط¨طھط¯ط§ ظˆط§ط±ط¯ ط­ط³ط§ط¨ ع©ط§ط±ط¨ط±غŒ ط®ظˆط¯ ط´ظˆغŒط¯.", "warning")
        return redirect(url_for('auth'))

    data = request.get_json(silent=True) or request.form
    recipient_raw = str(data.get('recipient_id') or '').strip()
    message_text = str(data.get('message_text') or data.get('message') or '').strip()

    if not recipient_raw.isdigit():
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
            return jsonify({"ok": False, "error": "ع¯غŒط±ظ†ط¯ظ‡ ظ…ط¹طھط¨ط± ظ†غŒط³طھ."}), 400
        flash("ظ„ط·ظپط§ظ‹ ظپط±ط¯ ظ…ظˆط±ط¯ ظ†ط¸ط± ط¨ط±ط§غŒ ط§ط±ط³ط§ظ„ ظ¾غŒط§ظ… ط±ط§ ط§ظ†طھط®ط§ط¨ ع©ظ†غŒط¯.", "danger")
        return redirect(url_for('pv_inbox'))

    recipient_id = int(recipient_raw)
    if recipient_id == user_id:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
            return jsonify({"ok": False, "error": "ط§ظ…ع©ط§ظ† ط§ط±ط³ط§ظ„ ظ¾غŒط§ظ… ط®طµظˆطµغŒ ط¨ظ‡ ط®ظˆط¯طھط§ظ† ظˆط¬ظˆط¯ ظ†ط¯ط§ط±ط¯."}), 400
        flash("ط§ظ…ع©ط§ظ† ط§ط±ط³ط§ظ„ ظ¾غŒط§ظ… ط®طµظˆطµغŒ ط¨ظ‡ ط®ظˆط¯طھط§ظ† ظˆط¬ظˆط¯ ظ†ط¯ط§ط±ط¯.", "warning")
        return redirect(url_for('pv_inbox', user_id=recipient_id))

    if not message_text:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
            return jsonify({"ok": False, "error": "ظ…طھظ† ظ¾غŒط§ظ… ظ†ظ…غŒâ€Œطھظˆط§ظ†ط¯ ط®ط§ظ„غŒ ط¨ط§ط´ط¯."}), 400
        flash("ظ…طھظ† ظ¾غŒط§ظ… ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯.", "warning")
        return redirect(url_for('pv_inbox', user_id=recipient_id))

    conn = get_db()
    _ensure_direct_messages_schema(conn)

    recipient = conn.execute("SELECT id, display_name FROM users WHERE id = ?", (recipient_id,)).fetchone()
    if not recipient:
        conn.close()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
            return jsonify({"ok": False, "error": "ع©ط§ط±ط¨ط± ظ…ظˆط±ط¯ ظ†ط¸ط± غŒط§ظپطھ ظ†ط´ط¯."}), 404
        flash("ع©ط§ط±ط¨ط± ظ…ظˆط±ط¯ ظ†ط¸ط± غŒط§ظپطھ ظ†ط´ط¯.", "danger")
        return redirect(url_for('pv_inbox'))

    cur = conn.execute('''
        INSERT INTO direct_messages (sender_id, recipient_id, message_text, is_read)
        VALUES (?, ?, ?, 0)
    ''', (user_id, recipient_id, message_text))
    conn.commit()
    msg_id = cur.lastrowid
    msg_row = conn.execute('''
        SELECT id, sender_id, recipient_id, message_text, is_read, created_at
        FROM direct_messages
        WHERE id = ?
    ''', (msg_id,)).fetchone()
    conn.close()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
        return jsonify({
            "ok": True,
            "message": {
                "id": msg_row['id'],
                "sender_id": msg_row['sender_id'],
                "recipient_id": msg_row['recipient_id'],
                "message_text": msg_row['message_text'],
                "created_at": msg_row['created_at'],
            }
        })

    return redirect(url_for('pv_inbox', user_id=recipient_id))


@app.route('/api/pv/messages/<int:partner_id>', methods=['GET'], endpoint='api_pv_messages')
def api_pv_messages_view(partner_id):
    user_id = _get_dm_current_user_id()
    if not user_id:
        return jsonify({"ok": False, "error": "Unauthorized"}), 401

    after_id = request.args.get('after_id', default=0, type=int)

    conn = get_db()
    _ensure_direct_messages_schema(conn)

    conn.execute('''
        UPDATE direct_messages
        SET is_read = 1
        WHERE sender_id = ? AND recipient_id = ? AND is_read = 0
    ''', (partner_id, user_id))

    rows = conn.execute('''
        SELECT id, sender_id, recipient_id, message_text, is_read, created_at
        FROM direct_messages
        WHERE ((sender_id = ? AND recipient_id = ?) OR (sender_id = ? AND recipient_id = ?))
          AND id > ?
        ORDER BY id ASC
    ''', (user_id, partner_id, partner_id, user_id, after_id)).fetchall()
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "messages": [
            {
                "id": r['id'],
                "sender_id": r['sender_id'],
                "recipient_id": r['recipient_id'],
                "message_text": r['message_text'],
                "created_at": r['created_at'],
                "is_mine": (r['sender_id'] == user_id),
            }
            for r in rows
        ]
    })


@app.route('/groups/<int:group_id>/add-member', methods=['POST'], endpoint='add_group_member')
@login_required()
def group_add_member_view(group_id):
    conn = get_db()
    _ensure_group_tables(conn)

    user_id = session.get('user_id')
    user_role = session.get('role')

    group = conn.execute("SELECT * FROM study_groups WHERE id = ?", (group_id,)).fetchone()
    if not group:
        conn.close()
        flash("ع¯ط±ظˆظ‡ ظ…ظˆط±ط¯ ظ†ط¸ط± غŒط§ظپطھ ظ†ط´ط¯.", "danger")
        return redirect(url_for('index'))

    actor_group_role = _get_user_group_role(conn, group, user_id, user_role)
    if actor_group_role not in GROUP_MANAGER_ROLES and not _is_school_admin_or_deputy(conn, user_id, user_role):
        conn.close()
        flash("ط´ظ…ط§ ظ…ط¬ظˆط² ط§ظپط²ظˆط¯ظ† ط¹ط¶ظˆ ط¨ظ‡ ط§غŒظ† ع¯ط±ظˆظ‡ ط±ط§ ظ†ط¯ط§ط±غŒط¯.", "danger")
        return redirect(request.referrer or url_for('pv_inbox'))

    target_user_id = _safe_int(request.form.get('member_id') or request.form.get('user_id'), 0)
    member_role = (request.form.get('role') or 'member').strip().lower()
    if member_role not in GROUP_ROLES:
        member_role = 'member'

    target_user = conn.execute(
        "SELECT id, display_name, role FROM users WHERE id = ?",
        (target_user_id,)
    ).fetchone()
    if not target_user:
        conn.close()
        flash("ع©ط§ط±ط¨ط± ط§ظ†طھط®ط§ط¨â€Œط´ط¯ظ‡ غŒط§ظپطھ ظ†ط´ط¯.", "danger")
        return redirect(request.referrer or url_for('pv_inbox'))

    conn.execute('''
        INSERT INTO study_group_members (group_id, user_id, role)
        VALUES (?, ?, ?)
        ON CONFLICT(group_id, user_id) DO UPDATE SET role = excluded.role
    ''', (group_id, target_user_id, member_role))
    conn.commit()
    conn.close()

    flash(f"آ«{target_user['display_name']}آ» ط¨ظ‡ ع¯ط±ظˆظ‡ ط§ط¶ط§ظپظ‡ ط´ط¯.", "success")
    return redirect(url_for('pv_inbox', user_id=target_user_id))
import os
from flask import send_from_directory, Response

DOWNLOADS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads")
os.makedirs(DOWNLOADS_DIR, exist_ok=True)


@app.route("/downloads/RASA_App_Standalone.html")
def download_standalone_html():
    safe_name = "RASA_App_Standalone.html"
    file_path = os.path.join(DOWNLOADS_DIR, safe_name)
    if os.path.isfile(file_path):
        return send_from_directory(DOWNLOADS_DIR, safe_name, as_attachment=True)

    html_app = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<title>ط¨ط±ظ†ط§ظ…ظ‡ ط±ط³ط§ (RASA) - ظ†ط³ط®ظ‡ ظ…ط³طھظ‚ظ„</title>
<style>
  body { font-family: Tahoma, sans-serif; background: #f3f4f6; margin: 0; padding: 24px; color: #111827; }
  .box { max-width: 680px; margin: 0 auto; background: #fff; padding: 24px; border-radius: 14px; box-shadow: 0 4px 14px rgba(0,0,0,.07); }
  h1 { margin-top: 0; font-size: 22px; }
  .meta { color: #4b5563; font-size: 13px; margin-bottom: 16px; }
  label { display: block; font-weight: bold; margin-top: 10px; font-size: 13px; }
  select, input, button, a.btn-link { font-family: Tahoma, sans-serif; padding: 9px 14px; border-radius: 8px; border: 1px solid #cbd5e1; margin-top: 8px; text-decoration: none; display: inline-block; }
  select, input[type="text"] { width: 100%; box-sizing: border-box; }
  .btn-save { background: #16a34a; color: #fff; border: none; font-weight: bold; cursor: pointer; }
  .btn-link { background: #2563eb; color: #fff; border: none; font-weight: bold; }
</style>
</head>
<body>
<div class="box">
  <h1>ط³ط§ظ…ط§ظ†ظ‡ ظ‡ظˆط´ظ…ظ†ط¯ غŒط§ط¯ع¯غŒط±غŒ ط±ط³ط§ (RASA)</h1>
  <div class="meta">ط³ط§ط²ظ†ط¯ظ‡: ظپط§ط¦ط²ظ‡ ط±ط¶ط§غŒغŒ</div>
  <label>ط§ظ†طھط®ط§ط¨ ظ¾ط§غŒظ‡ طھط­طµغŒظ„غŒ:</label>
  <select id="gradeSel">
    <option>ظ¾ط§غŒظ‡ ع†ظ‡ط§ط±ظ…</option>
    <option>ظ¾ط§غŒظ‡ ظ¾ظ†ط¬ظ…</option>
    <option>ظ¾ط§غŒظ‡ ط´ط´ظ…</option>
    <option>ظ¾ط§غŒظ‡ ظ‡ظپطھظ…</option>
    <option>ظ¾ط§غŒظ‡ ظ‡ط´طھظ…</option>
    <option>ظ¾ط§غŒظ‡ ظ†ظ‡ظ…</option>
    <option>ظ¾ط§غŒظ‡ ط¯ظ‡ظ…</option>
    <option>ظ¾ط§غŒظ‡ غŒط§ط²ط¯ظ‡ظ…</option>
    <option selected>ظ¾ط§غŒظ‡ ط¯ظˆط§ط²ط¯ظ‡ظ…</option>
  </select>
  <label>ط¹ظ†ظˆط§ظ† ط¢ط²ظ…ظˆظ† غŒط§ طھظ…ط±غŒظ† ط³ط±غŒط¹:</label>
  <input type="text" id="titleInp" placeholder="ظ…ط«ظ„ط§ظ‹: طھظ…ط±غŒظ† ظ…ط±ظˆط± ظپطµظ„ ط§ظˆظ„">
  <div>
    <button type="button" class="btn-save" onclick="saveNote()">ط«ط¨طھ غŒط§ط¯ط¯ط§ط´طھ ط¯ط± ط¨ط±ظ†ط§ظ…ظ‡</button>
    <a class="btn-link" href="http://127.0.0.1:5000/">ظˆط±ظˆط¯ ط¨ظ‡ ط³ط§ظ…ط§ظ†ظ‡</a>
  </div>
  <p id="statusMsg" style="color:#0f766e; font-weight:bold;"></p>
</div>
<script>
function saveNote() {
  var g = document.getElementById("gradeSel").value;
  var t = document.getElementById("titleInp").value.trim();
  document.getElementById("statusMsg").textContent = "ط«ط¨طھ ط´ط¯: " + g + (t ? " - " + t : "");
}
</script>
</body>
</html>
"""
    return Response(
        html_app.encode("utf-8"),
        mimetype="text/html; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="RASA_App_Standalone.html"'},
    )

@app.after_request
def clean_hash_and_scroll(response):
    if response.mimetype == "text/html":
        inject_script = """
        <script>
        (function() {
            function stripHash() {
                if (window.location.hash) {
                    history.replaceState(null, "", window.location.pathname + window.location.search);
                }
            }
            stripHash();

            document.addEventListener("click", function(e) {
                const el = e.target.closest("a, button");
                if (!el) return;

                const href = (el.getAttribute("href") || "").trim();
                if (href === "#" || href.startsWith("#") || href === "javascript:void(0)" || href === "") {
                    e.preventDefault();
                    window.scrollTo({ top: 0, left: 0, behavior: "smooth" });
                    document.documentElement.scrollTop = 0;
                    document.body.scrollTop = 0;
                }
                setTimeout(stripHash, 0);
            }, true);

            window.addEventListener("hashchange", function(e) {
                e.preventDefault();
                stripHash();
            }, true);
        })();
        </script>
        """
        body = response.get_data(as_text=True)
        if "</body>" in body:
            body = body.replace("</body>", inject_script + "\n</body>", 1)
            response.set_data(body)
    return response
@app.after_request
def clean_hash_and_scroll(response):
    if response.mimetype == "text/html":
        inject_script = """
        <script>
        (function() {
            function stripBareHash() {
                if (window.location.hash === "#") {
                    history.replaceState(null, "", window.location.pathname + window.location.search);
                }
            }
            stripBareHash();

            document.addEventListener("click", function(e) {
                const link = e.target.closest("a");
                if (!link) return;

                const href = (link.getAttribute("href") || "").trim();
                if (href === "#") {
                    e.preventDefault();
                }
                setTimeout(stripBareHash, 0);
            });

            window.addEventListener("hashchange", stripBareHash);
        })();
        </script>
        """
        body = response.get_data(as_text=True)
        if "</body>" in body:
            body = body.replace("</body>", inject_script + "\n</body>", 1)
            response.set_data(body)
    return response

@app.after_request
def clean_hash_and_scroll(response):
    if response.mimetype == "text/html":
        inject_script = """
        <script>
        (function() {
            function stripBareHash() {
                if (window.location.hash === "#") {
                    history.replaceState(null, "", window.location.pathname + window.location.search);
                }
            }
            stripBareHash();

            document.addEventListener("click", function(e) {
                const link = e.target.closest("a");
                if (!link) return;

                const href = (link.getAttribute("href") || "").trim();
                if (href === "#") {
                    e.preventDefault();
                }
                setTimeout(stripBareHash, 0);
            });

            window.addEventListener("hashchange", stripBareHash);
        })();
        </script>
        """
        body = response.get_data(as_text=True)
        if "</body>" in body:
            body = body.replace("</body>", inject_script + "\n</body>", 1)
            response.set_data(body)
    return response

@app.after_request
def clean_hash_and_scroll(response):
    if response.mimetype == "text/html":
        inject_script = """
        <script>
        (function() {
            function stripBareHash() {
                if (window.location.hash === "#") {
                    history.replaceState(null, "", window.location.pathname + window.location.search);
                }
            }
            stripBareHash();

            document.addEventListener("click", function(e) {
                const link = e.target.closest("a");
                if (!link) return;

                const href = (link.getAttribute("href") || "").trim();
                if (href === "#") {
                    e.preventDefault();
                }
                setTimeout(stripBareHash, 0);
            });

            window.addEventListener("hashchange", stripBareHash);
        })();
        </script>
        """
        body = response.get_data(as_text=True)
        if "</body>" in body:
            body = body.replace("</body>", inject_script + "\n</body>", 1)
            response.set_data(body)
    return response


# === RASA SMART GRADES, GROUPS & PANELS UPGRADE ===
from flask import jsonify
import secrets

def _ensure_rasa_extended_tables(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT DEFAULT '',
            invite_code TEXT UNIQUE,
            owner_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role_in_group TEXT DEFAULT 'member',
            joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id, user_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            sender_name TEXT DEFAULT '',
            sender_role TEXT DEFAULT '',
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS grades_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            student_name TEXT NOT NULL,
            student_username TEXT DEFAULT '',
            subject TEXT NOT NULL,
            score REAL NOT NULL,
            recorded_date TEXT NOT NULL,
            recipient TEXT DEFAULT 'student',
            recorded_by_id INTEGER,
            recorded_by_name TEXT DEFAULT '',
            recorded_by_role TEXT DEFAULT '',
            note TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS system_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_user_id INTEGER,
            target_username TEXT DEFAULT '',
            recipient_group TEXT DEFAULT 'student',
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            is_read INTEGER DEFAULT 0
        )
    """)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(study_groups)").fetchall()]
    if "invite_code" not in cols:
        conn.execute("ALTER TABLE study_groups ADD COLUMN invite_code TEXT")
    if "subject" not in cols:
        conn.execute("ALTER TABLE study_groups ADD COLUMN subject TEXT DEFAULT ''")
    for g in conn.execute("SELECT id, invite_code FROM study_groups WHERE invite_code IS NULL OR invite_code = ''").fetchall():
        code = secrets.token_hex(3).upper()
        conn.execute("UPDATE study_groups SET invite_code = ? WHERE id = ?", (code, g[0]))
    conn.commit()

def _build_smart_grade_insights(grade_rows):
    by_student = {}
    by_subject = {}
    for row in grade_rows:
        d = dict(row)
        sname = d.get("student_name") or "\u062f\u0627\u0646\u0634\u200c\u0622\u0645\u0648\u0632"
        subj = d.get("subject") or "\u0639\u0645\u0648\u0645\u06cc"
        try:
            sc = float(d.get("score", 0))
        except Exception:
            sc = 0.0
        by_student.setdefault(sname, []).append((subj, sc, d.get("recorded_date", "")))
        by_subject.setdefault(subj, []).append(sc)

    student_summaries = []
    for sname, items in by_student.items():
        avg = round(sum(x[1] for x in items) / max(len(items), 1), 2)
        weak = [x[0] for x in items if x[1] < 12]
        if avg >= 17:
            status = "\u0639\u0627\u0644\u06cc \u0648 \u067e\u06cc\u0634\u0631\u0648"
            advice = "\u0627\u062f\u0627\u0645\u0647 \u062a\u0645\u0631\u06cc\u0646\u0647\u0627\u06cc \u0686\u0627\u0644\u0634\u06cc \u0648 \u0646\u0642\u0634 \u0647\u0645\u200c\u06cc\u0627\u0631 \u062f\u0631 \u06af\u0631\u0648\u0647."
        elif avg >= 14:
            status = "\u0642\u0627\u0628\u0644 \u0642\u0628\u0648\u0644"
            advice = "\u0628\u0627 \u0645\u0631\u0648\u0631 \u0647\u0641\u062a\u06af\u06cc \u0645\u06cc\u062a\u0648\u0627\u0646\u062f \u0628\u0647 \u062a\u0631\u0627\u0632 \u0639\u0627\u0644\u06cc \u0628\u0631\u0633\u062f."
        else:
            status = "\u0646\u06cc\u0627\u0632 \u0628\u0647 \u062a\u0648\u062c\u0647 \u0648\u06cc\u0698\u0647"
            advice = "\u0627\u0631\u0633\u0627\u0644 \u062a\u0645\u0631\u06cc\u0646 \u062c\u0628\u0631\u0627\u0646\u06cc \u0648 \u067e\u06cc\u06af\u06cc\u0631\u06cc \u0645\u0633\u062a\u0645\u0631."
        student_summaries.append({
            "student_name": sname,
            "avg": avg,
            "count": len(items),
            "weak_subjects": ", ".join(weak) if weak else "\u0645\u0648\u0631\u062f\u06cc \u062b\u0628\u062a \u0646\u0634\u062f\u0647",
            "status": status,
            "advice": advice,
        })

    subject_averages = [
        {"subject": subj, "avg": round(sum(vals) / len(vals), 2), "count": len(vals)}
        for subj, vals in by_subject.items()
    ]
    return student_summaries, subject_averages

@app.route("/api/group/<int:group_id>/send", methods=["POST"])
def api_send_group_message(group_id):
    if "user_id" not in session:
        return jsonify({"ok": False, "error": "\u0644\u0637\u0641\u0627\u064b \u0648\u0627\u0631\u062f \u0634\u0648\u06cc\u062f."}), 401
    data = request.get_json(silent=True) or {}
    content = (data.get("content") or request.form.get("content") or "").strip()
    if not content:
        return jsonify({"ok": False, "error": "\u0645\u062a\u0646 \u067e\u06cc\u0627\u0645 \u062e\u0627\u0644\u06cc \u0627\u0633\u062a."}), 400

    conn = get_db()
    _ensure_rasa_extended_tables(conn)
    grp = conn.execute("SELECT * FROM study_groups WHERE id = ?", (group_id,)).fetchone()
    if not grp:
        conn.close()
        return jsonify({"ok": False, "error": "\u06af\u0631\u0648\u0647 \u06cc\u0627\u0641\u062a \u0646\u0634\u062f."}), 404

    uid = session["user_id"]
    role = session.get("role", "student")
    uname = session.get("display_name") or session.get("username") or "\u06a9\u0627\u0631\u0628\u0631"

    mem = conn.execute("SELECT id FROM group_members WHERE group_id = ? AND user_id = ?", (group_id, uid)).fetchone()
    if not mem and role in ("student",):
        conn.execute("INSERT OR IGNORE INTO group_members (group_id, user_id, role_in_group) VALUES (?, ?, 'member')", (group_id, uid))

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur = conn.execute(
        "INSERT INTO group_messages (group_id, sender_id, sender_name, sender_role, content, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (group_id, uid, uname, role, content, now_str)
    )
    msg_id = cur.lastrowid
    conn.commit()
    conn.close()
    return jsonify({
        "ok": True,
        "message": {
            "id": msg_id,
            "group_id": group_id,
            "sender_id": uid,
            "sender_name": uname,
            "sender_role": role,
            "content": content,
            "created_at": now_str,
        }
    })

@app.route("/groups/action", methods=["POST"])
def groups_action():
    if "user_id" not in session:
        flash("\u0627\u0628\u062a\u062f\u0627 \u0648\u0627\u0631\u062f \u0633\u0627\u0645\u0627\u0646\u0647 \u0634\u0648\u06cc\u062f.", "warning")
        return redirect(url_for("auth"))

    conn = get_db()
    _ensure_rasa_extended_tables(conn)
    act = (request.form.get("action") or "").strip()
    uid = session["user_id"]
    role = session.get("role", "student")

    if act == "join_by_code" and role == "student":
        raw_code = (request.form.get("invite_code") or "").strip()
        # Accept full link or code at end
        code = raw_code.rstrip("/").split("/")[-1].split("=")[-1].strip().upper()
        grp = conn.execute("SELECT * FROM study_groups WHERE UPPER(invite_code) = ?", (code,)).fetchone()
        if not grp:
            conn.close()
            flash("\u06a9\u062f \u06cc\u0627 \u0644\u06cc\u0646\u06a9 \u062f\u0639\u0648\u062a \u06af\u0631\u0648\u0647 \u0645\u0639\u062a\u0628\u0631 \u0646\u06cc\u0633\u062a.", "danger")
            return redirect(request.referrer or url_for("student_dashboard"))
        conn.execute("INSERT OR IGNORE INTO group_members (group_id, user_id, role_in_group) VALUES (?, ?, 'member')", (grp["id"], uid))
        conn.commit()
        conn.close()
        flash(f"\u0628\u0627 \u0645\u0648\u0641\u0642\u06cc\u062a \u0648\u0627\u0631\u062f \u06af\u0631\u0648\u0647 \u00ab{grp['title']}\u00bb \u0634\u062f\u06cc\u062f.", "success")
        return redirect(url_for("student_dashboard", group_id=grp["id"]))

    if act == "create_group" and role in ("teacher", "deputy", "principal"):
        title = (request.form.get("title") or "").strip()
        subject = (request.form.get("subject") or "\u062f\u0631\u0633\u06cc").strip()
        if title:
            code = secrets.token_hex(3).upper()
            cur = conn.execute(
                "INSERT INTO study_groups (title, subject, invite_code, owner_id) VALUES (?, ?, ?, ?)",
                (title, subject, code, uid)
            )
            gid = cur.lastrowid
            conn.execute("INSERT OR IGNORE INTO group_members (group_id, user_id, role_in_group) VALUES (?, ?, 'owner')", (gid, uid))
            conn.commit()
            flash(f"\u06af\u0631\u0648\u0647 \u00ab{title}\u00bb \u0628\u0627 \u06a9\u062f \u062f\u0639\u0648\u062a {code} \u0633\u0627\u062e\u062a\u0647 \u0634\u062f.", "success")
        conn.close()
        return redirect(request.referrer or url_for("teacher_dashboard"))

    if act == "invite_student" and role in ("teacher", "deputy", "principal"):
        group_id = request.form.get("group_id", type=int)
        target_username = (request.form.get("target_username") or "").strip().lower()
        send_mode = (request.form.get("send_mode") or "both").strip()
        grp = conn.execute("SELECT * FROM study_groups WHERE id = ?", (group_id,)).fetchone()
        stu = conn.execute("SELECT * FROM users WHERE LOWER(username) = ?", (target_username,)).fetchone()
        if not grp:
            conn.close()
            flash("\u06af\u0631\u0648\u0647 \u0627\u0646\u062a\u062e\u0627\u0628 \u0646\u0634\u062f\u0647 \u0627\u0633\u062a.", "danger")
            return redirect(request.referrer or url_for("teacher_dashboard"))
        if not stu:
            conn.close()
            flash(f"\u06a9\u0627\u0631\u0628\u0631\u06cc \u0628\u0627 \u0646\u0627\u0645 \u00ab{target_username}\u00bb \u067e\u06cc\u062f\u0627 \u0646\u0634\u062f.", "danger")
            return redirect(request.referrer or url_for("teacher_dashboard"))
        conn.execute("INSERT OR IGNORE INTO group_members (group_id, user_id, role_in_group) VALUES (?, ?, 'member')", (group_id, stu["id"]))
        invite_link = url_for("student_dashboard", group_id=group_id, code=grp["invite_code"], _external=True)
        detail = []
        if send_mode in ("username", "both"):
            detail.append(f"\u0646\u0627\u0645 \u06a9\u0627\u0631\u0628\u0631\u06cc: {stu['username']}")
        if send_mode in ("link", "both"):
            detail.append(f"\u0644\u06cc\u0646\u06a9/\u06a9\u062f \u0648\u0631\u0648\u062f: {invite_link} (\u06a9\u062f: {grp['invite_code']})")
        body_txt = f"\u0634\u0645\u0627 \u0628\u0647 \u06af\u0631\u0648\u0647 \u00ab{grp['title']}\u00bb \u062f\u0639\u0648\u062a \u0634\u062f\u06cc\u062f. " + " | ".join(detail)
        conn.execute(
            "INSERT INTO system_notifications (target_user_id, target_username, recipient_group, title, body, created_at) VALUES (?, ?, 'student', ?, ?, ?)",
            (stu["id"], stu["username"], f"\u062f\u0639\u0648\u062a \u0628\u0647 \u06af\u0631\u0648\u0647 {grp['title']}", body_txt, datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conn.execute(
            "INSERT INTO group_messages (group_id, sender_id, sender_name, sender_role, content, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (group_id, uid, session.get("display_name") or "\u0645\u0639\u0644\u0645", role, f"\u062f\u0639\u0648\u062a \u0627\u0631\u0633\u0627\u0644 \u0634\u062f \u0628\u0631\u0627\u06cc {stu['display_name']} (@{stu['username']})", datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conn.commit()
        conn.close()
        flash(f"\u062f\u0639\u0648\u062a \u06af\u0631\u0648\u0647 \u0628\u0631\u0627\u06cc {stu['display_name']} \u0627\u0631\u0633\u0627\u0644 \u0634\u062f.", "success")
        return redirect(request.referrer or url_for("teacher_dashboard"))

    conn.close()
    return redirect(request.referrer or url_for("index"))

@app.route("/grades/save", methods=["POST"])
def save_grade_record():
    if "user_id" not in session or session.get("role") not in ("teacher", "deputy", "principal"):
        flash("\u0641\u0642\u0637 \u0645\u0639\u0644\u0645\u060c \u0645\u0639\u0627\u0648\u0646 \u0648 \u0645\u062f\u06cc\u0631 \u0627\u0645\u06a9\u0627\u0646 \u062b\u0628\u062a \u0648 \u0648\u06cc\u0631\u0627\u06cc\u0634 \u0646\u0645\u0631\u0647 \u062f\u0627\u0631\u0646\u062f.", "danger")
        return redirect(request.referrer or url_for("index"))

    conn = get_db()
    _ensure_rasa_extended_tables(conn)

    grade_id = request.form.get("grade_id", type=int)
    student_name = (request.form.get("student_name") or "").strip()
    student_username = (request.form.get("student_username") or "").strip().lower()
    subject = (request.form.get("subject") or "").strip()
    recorded_date = (request.form.get("recorded_date") or datetime.now().strftime("%Y-%m-%d")).strip()
    recipient = (request.form.get("recipient") or "student").strip()
    note = (request.form.get("note") or "").strip()

    try:
        score = float(request.form.get("score", ""))
    except Exception:
        conn.close()
        flash("\u0645\u0642\u062f\u0627\u0631 \u0646\u0645\u0631\u0647 \u0646\u0627\u0645\u0639\u062a\u0628\u0631 \u0627\u0633\u062a.", "danger")
        return redirect(request.referrer or url_for("index"))

    stu_row = None
    if student_username:
        stu_row = conn.execute("SELECT * FROM users WHERE LOWER(username) = ?", (student_username,)).fetchone()
    if not stu_row and student_name:
        stu_row = conn.execute("SELECT * FROM users WHERE display_name LIKE ?", (f"%{student_name}%",)).fetchone()

    if not student_name and stu_row:
        student_name = stu_row["display_name"]
    if not student_username and stu_row:
        student_username = stu_row["username"]

    if not student_name or not subject:
        conn.close()
        flash("\u0646\u0627\u0645 \u0641\u0631\u062f \u0648 \u0646\u0627\u0645 \u062f\u0631\u0633 \u0627\u0644\u0632\u0627\u0645\u06cc \u0627\u0633\u062a.", "danger")
        return redirect(request.referrer or url_for("index"))

    actor_id = session["user_id"]
    actor_name = session.get("display_name") or session.get("username") or "\u06a9\u0627\u0631\u0628\u0631"
    actor_role = session.get("role", "teacher")

    if grade_id:
        conn.execute(
            """UPDATE grades_records
               SET student_id = ?, student_name = ?, student_username = ?, subject = ?, score = ?,
                   recorded_date = ?, recipient = ?, recorded_by_id = ?, recorded_by_name = ?, recorded_by_role = ?, note = ?
               WHERE id = ?""",
            (stu_row["id"] if stu_row else None, student_name, student_username, subject, score,
             recorded_date, recipient, actor_id, actor_name, actor_role, note, grade_id)
        )
        action_label = "\u0648\u06cc\u0631\u0627\u06cc\u0634 \u0634\u062f"
    else:
        conn.execute(
            """INSERT INTO grades_records
               (student_id, student_name, student_username, subject, score, recorded_date, recipient, recorded_by_id, recorded_by_name, recorded_by_role, note)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (stu_row["id"] if stu_row else None, student_name, student_username, subject, score,
             recorded_date, recipient, actor_id, actor_name, actor_role, note)
        )
        action_label = "\u062b\u0628\u062a \u0634\u062f"

    notif_title = f"\u0646\u0645\u0631\u0647 \u062f\u0631\u0633 {subject} {action_label}"
    notif_body = (
        f"\u0646\u0627\u0645 \u0641\u0631\u062f: {student_name} | "
        f"\u062f\u0631\u0633: {subject} | "
        f"\u0646\u0645\u0631\u0647: {score} | "
        f"\u062a\u0627\u0631\u06cc\u062e \u062b\u0628\u062a: {recorded_date} | "
        f"\u062b\u0628\u062a\u200c\u06a9\u0646\u0646\u062f\u0647: {actor_name}"
    )
    conn.execute(
        "INSERT INTO system_notifications (target_user_id, target_username, recipient_group, title, body, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (stu_row["id"] if stu_row else None, student_username, recipient, notif_title, notif_body, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    conn.close()
    flash(f"\u0646\u0645\u0631\u0647 {student_name} \u062f\u0631 \u062f\u0631\u0633 {subject} {action_label} \u0648 \u067e\u06cc\u0627\u0645 \u0627\u0637\u0644\u0627\u0639\u200c\u0631\u0633\u0627\u0646\u06cc \u0627\u0631\u0633\u0627\u0644 \u0634\u062f.", "success")
    return redirect(request.referrer or url_for("index"))

@app.context_processor
def inject_rasa_global_data():
    if "user_id" not in session:
        return {}
    try:
        conn = get_db()
        _ensure_rasa_extended_tables(conn)
        uid = session["user_id"]
        role = session.get("role", "student")
        uname = (session.get("username") or "").lower()

        all_groups = conn.execute("SELECT * FROM study_groups ORDER BY id DESC").fetchall()
        my_member_ids = {r[0] for r in conn.execute("SELECT group_id FROM group_members WHERE user_id = ?", (uid,)).fetchall()}
        if role in ("teacher", "deputy", "principal"):
            visible_groups = [dict(g) for g in all_groups]
        else:
            visible_groups = [dict(g) for g in all_groups if g["id"] in my_member_ids]

        active_gid = request.args.get("group_id", type=int) or (visible_groups[0]["id"] if visible_groups else None)
        active_group = next((g for g in visible_groups if g["id"] == active_gid), None)
        group_messages = []
        if active_group:
            group_messages = [
                dict(m) for m in conn.execute(
                    "SELECT * FROM group_messages WHERE group_id = ? ORDER BY id ASC",
                    (active_group["id"],)
                ).fetchall()
            ]

        grade_rows = conn.execute("SELECT * FROM grades_records ORDER BY id DESC").fetchall()
        grades_list = [dict(r) for r in grade_rows]
        student_summaries, subject_averages = _build_smart_grade_insights(grade_rows)

        notifs = [
            dict(n) for n in conn.execute(
                """SELECT * FROM system_notifications
                   WHERE target_user_id = ? OR LOWER(target_username) = ? OR recipient_group IN ('all', ?)
                   ORDER BY id DESC LIMIT 20""",
                (uid, uname, role)
            ).fetchall()
        ]
        conn.close()
        return {
            "rasa_groups": visible_groups,
            "rasa_all_groups": [dict(g) for g in all_groups],
            "rasa_active_group": active_group,
            "rasa_group_messages": group_messages,
            "rasa_grades": grades_list,
            "rasa_student_summaries": student_summaries,
            "rasa_subject_averages": subject_averages,
            "rasa_notifications": notifs,
            "rasa_today": datetime.now().strftime("%Y-%m-%d"),
        }
    except Exception:
        return {}
# === END RASA UPGRADE ===


# === RASA GROUP MEDIA (TEXT, STICKER, AUDIO, VIDEO NOTE, FILE, IMAGE, VIDEO) ===
import uuid
from flask import send_from_directory

GROUP_MEDIA_DIR = os.path.join(app.root_path, "static", "uploads", "group_media")
os.makedirs(GROUP_MEDIA_DIR, exist_ok=True)

def _ensure_group_media_cols(conn):
    _ensure_rasa_extended_tables(conn)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(group_messages)").fetchall()]
    if "msg_type" not in cols:
        conn.execute("ALTER TABLE group_messages ADD COLUMN msg_type TEXT DEFAULT 'text'")
    if "media_url" not in cols:
        conn.execute("ALTER TABLE group_messages ADD COLUMN media_url TEXT DEFAULT ''")
    if "media_name" not in cols:
        conn.execute("ALTER TABLE group_messages ADD COLUMN media_name TEXT DEFAULT ''")
    conn.commit()

@app.route("/uploads/group_media/<path:filename>")
def serve_group_media(filename):
    return send_from_directory(GROUP_MEDIA_DIR, filename)

@app.route("/api/group/<int:group_id>/send-media", methods=["POST"])
def api_send_group_media(group_id):
    if "user_id" not in session:
        return jsonify({"ok": False, "error": "\u0644\u0637\u0641\u0627\u064b \u0648\u0627\u0631\u062f \u0634\u0648\u06cc\u062f."}), 401

    conn = get_db()
    _ensure_group_media_cols(conn)
    grp = conn.execute("SELECT * FROM study_groups WHERE id = ?", (group_id,)).fetchone()
    if not grp:
        conn.close()
        return jsonify({"ok": False, "error": "\u06af\u0631\u0648\u0647 \u06cc\u0627\u0641\u062a \u0646\u0634\u062f."}), 404

    uid = session["user_id"]
    role = session.get("role", "student")
    uname = session.get("display_name") or session.get("username") or "\u06a9\u0627\u0631\u0628\u0631"

    conn.execute(
        "INSERT OR IGNORE INTO group_members (group_id, user_id, role_in_group) VALUES (?, ?, ?)",
        (group_id, uid, "owner" if role in ("teacher", "deputy", "principal") else "member")
    )

    msg_type = (request.form.get("msg_type") or "text").strip().lower()
    allowed_types = {"text", "sticker", "audio", "video_note", "file", "image", "video"}
    if msg_type not in allowed_types:
        msg_type = "text"

    content = (request.form.get("content") or "").strip()
    sticker_val = (request.form.get("sticker") or "").strip()
    if msg_type == "sticker" and sticker_val:
        content = sticker_val

    media_url = ""
    media_name = ""
    uploaded = request.files.get("media_file")
    if uploaded and uploaded.filename:
        raw_name = os.path.basename(uploaded.filename)
        ext = os.path.splitext(raw_name)[1].lower()
        safe_name = f"{uuid.uuid4().hex}{ext}"
        save_path = os.path.join(GROUP_MEDIA_DIR, safe_name)
        uploaded.save(save_path)
        media_url = url_for("serve_group_media", filename=safe_name)
        media_name = raw_name
        if not content:
            content = raw_name

    if not content and not media_url:
        conn.close()
        return jsonify({"ok": False, "error": "\u067e\u06cc\u0627\u0645 \u06cc\u0627 \u0641\u0627\u06cc\u0644 \u0645\u0639\u062a\u0628\u0631\u06cc \u0627\u0631\u0633\u0627\u0644 \u0646\u0634\u062f."}), 400

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur = conn.execute(
        """INSERT INTO group_messages
           (group_id, sender_id, sender_name, sender_role, content, msg_type, media_url, media_name, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (group_id, uid, uname, role, content, msg_type, media_url, media_name, now_str)
    )
    mid = cur.lastrowid
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "message": {
            "id": mid,
            "group_id": group_id,
            "sender_id": uid,
            "sender_name": uname,
            "sender_role": role,
            "content": content,
            "msg_type": msg_type,
            "media_url": media_url,
            "media_name": media_name,
            "created_at": now_str,
        }
    })
# === END RASA GROUP MEDIA ===


# === RASA GROUP & PV MESSAGING PATCH ===
from flask import send_from_directory

RASA_MEDIA_FOLDER = os.path.join(app.root_path, "static", "uploads", "group_media")
os.makedirs(RASA_MEDIA_FOLDER, exist_ok=True)

def _rasa_current_user(conn):
    uid = session.get("user_id")
    uname = (session.get("username") or "").strip()
    dname = (session.get("display_name") or "").strip()
    role = (session.get("role") or "").strip()
    row = None
    if uid:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    if not row and uname:
        row = conn.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (uname,)).fetchone()
    if row:
        d = dict(row)
        real_id = d.get("id") or uid or 0
        real_name = d.get("display_name") or d.get("username") or dname or uname or "\u06a9\u0627\u0631\u0628\u0631"
        real_role = d.get("role") or role or "student"
        return real_id, real_name, real_role
    return (uid or 0), (dname or uname or "\u06a9\u0627\u0631\u0628\u0631"), (role or "student")

def _rasa_ensure_chat_schema(conn):
    try:
        _ensure_rasa_extended_tables(conn)
    except Exception:
        pass
    conn.execute("""
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT DEFAULT '',
            invite_code TEXT UNIQUE,
            owner_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role_in_group TEXT DEFAULT 'member',
            joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(group_id, user_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            sender_name TEXT DEFAULT '',
            sender_role TEXT DEFAULT '',
            content TEXT NOT NULL,
            msg_type TEXT DEFAULT 'text',
            media_url TEXT DEFAULT '',
            media_name TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pv_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            sender_name TEXT DEFAULT '',
            sender_role TEXT DEFAULT '',
            receiver_id INTEGER NOT NULL,
            receiver_name TEXT DEFAULT '',
            content TEXT NOT NULL,
            msg_type TEXT DEFAULT 'text',
            media_url TEXT DEFAULT '',
            media_name TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    gcols = [r[1] for r in conn.execute("PRAGMA table_info(group_messages)").fetchall()]
    for col, ddl in [
        ("msg_type", "ALTER TABLE group_messages ADD COLUMN msg_type TEXT DEFAULT 'text'"),
        ("media_url", "ALTER TABLE group_messages ADD COLUMN media_url TEXT DEFAULT ''"),
        ("media_name", "ALTER TABLE group_messages ADD COLUMN media_name TEXT DEFAULT ''"),
    ]:
        if col not in gcols:
            conn.execute(ddl)
    scols = [r[1] for r in conn.execute("PRAGMA table_info(study_groups)").fetchall()]
    if "invite_code" not in scols:
        conn.execute("ALTER TABLE study_groups ADD COLUMN invite_code TEXT")
    for g in conn.execute("SELECT id, invite_code FROM study_groups WHERE invite_code IS NULL OR invite_code = ''").fetchall():
        conn.execute("UPDATE study_groups SET invite_code = ? WHERE id = ?", (secrets.token_hex(3).upper(), g[0]))
    if conn.execute("SELECT COUNT(*) FROM study_groups").fetchone()[0] == 0:
        conn.execute("INSERT INTO study_groups (title, subject, invite_code, owner_id) VALUES (?, ?, ?, ?)",
                     ("\u06af\u0631\u0648\u0647 \u0639\u0645\u0648\u0645\u06cc \u0631\u064e\u0633\u0627", "\u0639\u0645\u0648\u0645\u06cc", "RASA01", 1))
    conn.commit()

def _rasa_save_upload(file_storage):
    if not file_storage or not file_storage.filename:
        return "", ""
    raw_name = os.path.basename(file_storage.filename)
    ext = os.path.splitext(raw_name)[1].lower()
    safe_name = f"{uuid.uuid4().hex}{ext}"
    file_storage.save(os.path.join(RASA_MEDIA_FOLDER, safe_name))
    return f"/static/uploads/group_media/{safe_name}", raw_name

@app.context_processor
def inject_rasa_groups_and_pv_contacts():
    try:
        conn = get_db()
        _rasa_ensure_chat_schema(conn)
        uid, uname, role = _rasa_current_user(conn)
        groups_rows = conn.execute("SELECT * FROM study_groups ORDER BY id DESC").fetchall()
        glist = []
        for g in groups_rows:
            gd = dict(g)
            gd["invite_code"] = gd.get("invite_code") or secrets.token_hex(3).upper()
            gd["group_link"] = f"/groups/join/{gd['id']}"
            glist.append(gd)
        users_rows = conn.execute(
            "SELECT id, display_name, username, role FROM users WHERE id != ? ORDER BY role ASC, display_name ASC",
            (uid,)
        ).fetchall()
        conn.close()
        return {
            "rasa_groups_list": glist,
            "rasa_pv_contacts": [dict(u) for u in users_rows],
            "rasa_me_id": uid,
            "rasa_me_name": uname,
            "rasa_me_role": role,
        }
    except Exception:
        return {}
# === END RASA GROUP & PV MESSAGING PATCH ===


# === RASA DEPUTY PANEL ROUTE ===
@app.route("/deputy")
def deputy_dashboard():
    conn = get_db()
    _rasa_ensure_chat_schema(conn)
    uid, uname, role = _rasa_current_user(conn)

    grades = []
    try:
        grades = [dict(r) for r in conn.execute("SELECT * FROM grades_records ORDER BY id DESC").fetchall()]
    except Exception:
        grades = []

    users_all = []
    try:
        users_all = [dict(r) for r in conn.execute("SELECT id, display_name, username, role FROM users ORDER BY display_name ASC").fetchall()]
    except Exception:
        users_all = []

    conn.close()
    return render_template(
        "deputy.html",
        rasa_grades=grades,
        rasa_users_all=users_all,
        deputy_user_name=uname,
        deputy_user_role=role or "deputy",
    )


# === RASA TEACHER DIRECT BLOCK ===
@app.route("/teacher", methods=["GET", "POST"], endpoint="teacher_dashboard")
def teacher_dashboard():
    conn = None
    try:
        conn = get_db()
    except Exception:
        conn = None

    uid = session.get("user_id") or 0
    uname = session.get("username") or "\u0645\u0639\u0644\u0645"
    role = session.get("role") or "teacher"
    grades = []
    groups_list = []
    pv_contacts = []

    if conn is not None:
        try:
            _rasa_ensure_chat_schema(conn)
        except Exception:
            pass
        try:
            uid, uname, role = _rasa_current_user(conn)
        except Exception:
            pass
        try:
            grades = [dict(r) for r in conn.execute("SELECT * FROM grades_records ORDER BY id DESC").fetchall()]
        except Exception:
            grades = []
        try:
            g_all = conn.execute("SELECT * FROM study_groups ORDER BY id DESC").fetchall()
            groups_list = [dict(r) for r in g_all]
        except Exception:
            groups_list = []
        try:
            u_all = conn.execute("SELECT id, display_name, username, role FROM users ORDER BY display_name ASC").fetchall()
            pv_contacts = [dict(r) for r in u_all]
        except Exception:
            pv_contacts = []
        try:
            conn.close()
        except Exception:
            pass

    return render_template(
        "teacher.html",
        rasa_grades=grades,
        rasa_groups_list=groups_list,
        rasa_pv_contacts=pv_contacts,
        rasa_me_id=uid,
        rasa_me_name=uname,
        rasa_me_role=role or "teacher",
    )
# === END RASA TEACHER DIRECT BLOCK ===

@app.route("/teacher", methods=["GET", "POST"], endpoint="rasa_teacher_panel")
def rasa_teacher_panel():
    conn = None
    try:
        conn = get_db()
    except Exception:
        conn = None

    uid = session.get("user_id") or 0
    uname = session.get("username") or "ظ…ط¹ظ„ظ…"
    role = session.get("role") or "teacher"
    grades = []
    groups_list = []
    pv_contacts = []

    if conn is not None:
        try:
            _rasa_ensure_chat_schema(conn)
        except Exception:
            pass
        try:
            uid, uname, role = _rasa_current_user(conn)
        except Exception:
            pass
        try:
            grades = [dict(r) for r in conn.execute("SELECT * FROM grades_records ORDER BY id DESC").fetchall()]
        except Exception:
            grades = []
        try:
            groups_list = [dict(r) for r in conn.execute("SELECT * FROM study_groups ORDER BY id DESC").fetchall()]
        except Exception:
            groups_list = []
        try:
            pv_contacts = [dict(r) for r in conn.execute("SELECT id, display_name, username, role FROM users ORDER BY display_name ASC").fetchall()]
        except Exception:
            pv_contacts = []
        try:
            conn.close()
        except Exception:
            pass

    return render_template(
        "teacher.html",
        rasa_grades=grades,
        rasa_groups_list=groups_list,
        rasa_pv_contacts=pv_contacts,
        rasa_me_id=uid,
        rasa_me_name=uname,
        rasa_me_role=role or "teacher",
    )




# === RASA FINAL SEND FIX START ===
import os as _rf_os
import time as _rf_time
import sqlite3 as _rf_sqlite3

_RF_UPLOAD_DIR = _rf_os.path.join("static", "uploads", "group_media")


def _rf_conn():
    db_file = _rf_os.path.join(_rf_os.path.dirname(_rf_os.path.abspath(__file__)), "rasa.db")
    c = _rf_sqlite3.connect(db_file)
    c.row_factory = _rf_sqlite3.Row
    return c


def _rf_init_db(c):
    _rf_os.makedirs(_RF_UPLOAD_DIR, exist_ok=True)
    c.execute("""
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT DEFAULT '',
            invite_code TEXT DEFAULT '',
            group_link TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER DEFAULT 0,
            sender_name TEXT DEFAULT '?????',
            sender_role TEXT DEFAULT 'teacher',
            msg_type TEXT DEFAULT 'text',
            content TEXT DEFAULT '',
            media_url TEXT DEFAULT '',
            media_name TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS pv_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER DEFAULT 0,
            sender_name TEXT DEFAULT '?????',
            sender_role TEXT DEFAULT 'teacher',
            receiver_id INTEGER NOT NULL,
            msg_type TEXT DEFAULT 'text',
            content TEXT DEFAULT '',
            media_url TEXT DEFAULT '',
            media_name TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    c.commit()


def _rf_save_file(f):
    if not f or not getattr(f, "filename", ""):
        return "", ""
    _rf_os.makedirs(_RF_UPLOAD_DIR, exist_ok=True)
    orig = f.filename
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", orig) or "file.bin"
    fname = f"{int(_rf_time.time() * 1000)}_{clean}"
    fpath = _rf_os.path.join(_RF_UPLOAD_DIR, fname)
    f.save(fpath)
    return "/" + fpath.replace("\\", "/"), orig


# === RASA FINAL SEND FIX END ===


# === RASA UNIFIED PANEL BLOCK START ===
import os as _ru_os
import re as _ru_re
import time as _ru_time
import sqlite3 as _ru_sqlite3

_RU_MEDIA_DIR = _ru_os.path.join("static", "uploads", "group_media")


def _ru_db():
    conn = sqlite3.connect("rasa.db", timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ru_ensure_tables(conn):
    _ru_os.makedirs(_RU_MEDIA_DIR, exist_ok=True)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT DEFAULT '',
            invite_code TEXT DEFAULT '',
            group_link TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER DEFAULT 0,
            sender_name TEXT DEFAULT '????',
            sender_role TEXT DEFAULT 'teacher',
            msg_type TEXT DEFAULT 'text',
            content TEXT DEFAULT '',
            media_url TEXT DEFAULT '',
            media_name TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    existing_gcols = {r[1] for r in conn.execute("PRAGMA table_info(group_messages)").fetchall()}
    for col, cdef in {
        "sender_id": "INTEGER DEFAULT 0",
        "sender_name": "TEXT DEFAULT '????'",
        "sender_role": "TEXT DEFAULT 'teacher'",
        "msg_type": "TEXT DEFAULT 'text'",
        "content": "TEXT DEFAULT ''",
        "media_url": "TEXT DEFAULT ''",
        "media_name": "TEXT DEFAULT ''",
        "created_at": "TEXT DEFAULT ''",
    }.items():
        if col not in existing_gcols:
            conn.execute(f"ALTER TABLE group_messages ADD COLUMN {col} {cdef}")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS pv_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER DEFAULT 0,
            sender_name TEXT DEFAULT '????',
            sender_role TEXT DEFAULT 'teacher',
            receiver_id INTEGER NOT NULL,
            msg_type TEXT DEFAULT 'text',
            content TEXT DEFAULT '',
            media_url TEXT DEFAULT '',
            media_name TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS grades_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            student_username TEXT DEFAULT '',
            subject TEXT NOT NULL,
            score REAL NOT NULL,
            recorded_date TEXT DEFAULT ''
        )
    """)
    conn.commit()


def _ru_save_upload(f_obj):
    if not f_obj or not getattr(f_obj, "filename", ""):
        return "", ""
    _ru_os.makedirs(_RU_MEDIA_DIR, exist_ok=True)
    orig = f_obj.filename
    safe = _ru_re.sub(r"[^A-Za-z0-9._-]", "_", orig) or "file.bin"
    fname = f"{int(_ru_time.time() * 1000)}_{safe}"
    fpath = _ru_os.path.join(_RU_MEDIA_DIR, fname)
    f_obj.save(fpath)
    return "/" + fpath.replace("\\", "/"), orig


@app.route("/favicon.ico", endpoint="ru_favicon")
def ru_favicon():
    return ("", 204)


import sqlite3

import sqlite3


def _ru_ensure_study_groups_schema(conn):
    info = conn.execute("PRAGMA table_info(study_groups)").fetchall()
    if not info:
        return set(), False

    cols = {row[1] for row in info}
    required = {
        "title": "TEXT",
        "subject": "TEXT DEFAULT ''",
        "invite_code": "TEXT",
        "group_link": "TEXT",
        "created_at": "TEXT",
    }

    added_cols = False
    for col, col_type in required.items():
        if col not in cols:
            conn.execute(f"ALTER TABLE study_groups ADD COLUMN {col} {col_type}")
            cols.add(col)
            added_cols = True

    if added_cols and "name" in cols:
        conn.execute(
            "UPDATE study_groups SET title = name WHERE (title IS NULL OR title = '') AND name IS NOT NULL"
        )
    if added_cols:
        conn.commit()

    name_notnull = any(row[1] == "name" and row[3] == 1 for row in info)
    return cols, name_notnull


import sqlite3
from flask import session


def _ru_current_teacher_id():
    for k in ("user_id", "rasa_user_id", "teacher_id", "id"):
        v = session.get(k)
        if v is not None and str(v).strip() != "":
            try:
                return int(v)
            except Exception:
                pass
    return 0


def _ru_ensure_study_groups_schema(conn):
    info = conn.execute("PRAGMA table_info(study_groups)").fetchall()
    if not info:
        return set(), False, False

    cols = {row[1] for row in info}
    required = {
        "title": "TEXT",
        "subject": "TEXT DEFAULT ''",
        "invite_code": "TEXT",
        "group_link": "TEXT",
        "created_at": "TEXT",
    }

    added_cols = False
    for col, col_type in required.items():
        if col not in cols:
            conn.execute(f"ALTER TABLE study_groups ADD COLUMN {col} {col_type}")
            cols.add(col)
            added_cols = True

    if added_cols and "name" in cols:
        conn.execute(
            "UPDATE study_groups SET title = name WHERE (title IS NULL OR title = '') AND name IS NOT NULL"
        )
    if added_cols:
        conn.commit()

    name_notnull = any(row[1] == "name" and row[3] == 1 for row in info)
    has_teacher_id = "teacher_id" in cols
    return cols, name_notnull, has_teacher_id


def _ru_resolve_teacher_id(conn):
    for k in ("user_id", "rasa_user_id", "teacher_id", "uid", "id"):
        v = session.get(k)
        if v is not None and str(v).strip().isdigit():
            val = int(v)
            if val > 0:
                return val

    for tbl in ("users", "teachers", "accounts"):
        try:
            row = conn.execute(f"SELECT id FROM {tbl} ORDER BY id ASC LIMIT 1").fetchone()
            if row and row[0] is not None:
                return int(row[0])
        except Exception:
            pass
    return 1


@app.route("/api/rasa/group/create", methods=["POST"])
def ru_group_create():
    title = (request.form.get("title") or request.form.get("name") or "ع¯ط±ظˆظ‡ ط¬ط¯غŒط¯").strip()
    subject = (request.form.get("subject") or "").strip()
    code_s = str(int(_ru_time.time()))[-6:]
    group_link = f"/join/{code_s}"
    created_at = _ru_time.strftime("%Y-%m-%d %H:%M")

    last_err = None
    for attempt in range(5):
        conn = _ru_db()
        try:
            conn.execute("PRAGMA busy_timeout = 15000")
            _ru_ensure_tables(conn)
            cols, name_notnull, has_teacher_id = _ru_ensure_study_groups_schema(conn)

            table_cols = {r[1] for r in conn.execute("PRAGMA table_info(study_groups)").fetchall()}
            teacher_id = _ru_resolve_teacher_id(conn)

            row_data = {
                "title": title,
                "subject": subject,
                "invite_code": code_s,
                "group_link": group_link,
                "created_at": created_at,
            }
            if "name" in table_cols:
                row_data["name"] = title
            if "teacher_id" in table_cols:
                row_data["teacher_id"] = int(teacher_id)
            if "created_by" in table_cols:
                row_data["created_by"] = int(teacher_id)

            insert_cols = [k for k in row_data.keys() if k in table_cols]
            insert_vals = [row_data[k] for k in insert_cols]

            placeholders = ", ".join(["?"] * len(insert_cols))
            sql = f"INSERT INTO study_groups ({', '.join(insert_cols)}) VALUES ({placeholders})"

            try:
                cur = conn.execute(sql, insert_vals)
            except sqlite3.IntegrityError as fk_err:
                if "FOREIGN KEY" in str(fk_err).upper():
                    conn.execute("PRAGMA foreign_keys = OFF")
                    cur = conn.execute(sql, insert_vals)
                else:
                    raise

            conn.commit()
            gid = cur.lastrowid

            return jsonify({
                "ok": True,
                "group": {
                    "id": gid,
                    "title": title,
                    "subject": subject,
                    "teacher_id": row_data.get("teacher_id"),
                    "invite_code": code_s,
                    "group_link": group_link,
                    "created_at": created_at,
                },
            })
        except sqlite3.OperationalError as e:
            last_err = e
            try:
                conn.rollback()
            except Exception:
                pass
            if "locked" in str(e).lower():
                _ru_time.sleep(0.25 * (attempt + 1))
                continue
            return jsonify({"ok": False, "error": str(e)}), 500
        except sqlite3.IntegrityError as e:
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({"ok": False, "error": f"{e} | teacher_id={teacher_id}"}), 400
        except Exception as e:
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({"ok": False, "error": str(e)}), 500
        finally:
            try:
                conn.close()
            except Exception:
                pass

    return jsonify({"ok": False, "error": f"database is locked: {last_err}"}), 503

@app.route("/api/rasa/group/<int:group_id>/messages", methods=["GET"], endpoint="ru_group_messages")
def ru_group_messages(group_id):
    conn = _ru_db()
    _ru_ensure_tables(conn)
    rows = conn.execute("SELECT * FROM group_messages WHERE group_id = ? ORDER BY id ASC", (group_id,)).fetchall()
    conn.close()
    return jsonify({"ok": True, "messages": [dict(r) for r in rows]})


@app.route("/api/rasa/group/<int:group_id>/send", methods=["POST"], endpoint="ru_group_send")
def ru_group_send(group_id):
    conn = _ru_db()
    _ru_ensure_tables(conn)
    msg_type = (request.form.get("msg_type") or "text").strip()
    content = (request.form.get("content") or "").strip()
    media_url, media_name = _ru_save_upload(request.files.get("media_file"))
    if not content and not media_url:
        content = "????"
    sender_id = int(session.get("user_id") or 0)
    sender_name = session.get("display_name") or session.get("username") or "????"
    sender_role = session.get("role") or "teacher"
    now_s = _ru_time.strftime("%Y-%m-%d %H:%M")
    cur = conn.execute(
        """
        INSERT INTO group_messages
            (group_id, sender_id, sender_name, sender_role, msg_type, content, media_url, media_name, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (group_id, sender_id, sender_name, sender_role, msg_type, content, media_url, media_name, now_s),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM group_messages WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return jsonify({"ok": True, "message": dict(row)})


@app.route("/api/rasa/pv/messages", methods=["GET"], endpoint="ru_pv_messages")
def ru_pv_messages():
    peer_id = request.args.get("peer_id", type=int)
    if not peer_id:
        return jsonify({"ok": True, "messages": []})
    me_id = int(session.get("user_id") or 0)
    conn = _ru_db()
    _ru_ensure_tables(conn)
    rows = conn.execute(
        """
        SELECT * FROM pv_messages
        WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?)
        ORDER BY id ASC
        """,
        (me_id, peer_id, peer_id, me_id),
    ).fetchall()
    conn.close()
    return jsonify({"ok": True, "messages": [dict(r) for r in rows]})


@app.route("/api/rasa/pv/send", methods=["POST"], endpoint="ru_pv_send")
def ru_pv_send():
    receiver_id = request.form.get("receiver_id", type=int) or 1
    conn = _ru_db()
    _ru_ensure_tables(conn)
    msg_type = (request.form.get("msg_type") or "text").strip()
    content = (request.form.get("content") or "").strip()
    media_url, media_name = _ru_save_upload(request.files.get("media_file"))
    if not content and not media_url:
        content = "????"
    sender_id = int(session.get("user_id") or 0)
    sender_name = session.get("display_name") or session.get("username") or "????"
    sender_role = session.get("role") or "teacher"
    now_s = _ru_time.strftime("%Y-%m-%d %H:%M")
    cur = conn.execute(
        """
        INSERT INTO pv_messages
            (sender_id, sender_name, sender_role, receiver_id, msg_type, content, media_url, media_name, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (sender_id, sender_name, sender_role, receiver_id, msg_type, content, media_url, media_name, now_s),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM pv_messages WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return jsonify({"ok": True, "message": dict(row)})


@app.route("/api/rasa/deputy/grade/save", methods=["POST"], endpoint="ru_grade_save")
def ru_grade_save():
    grade_id_raw = (request.form.get("grade_id") or "").strip()
    student_name = (request.form.get("student_name") or "").strip()
    student_username = (request.form.get("student_username") or "").strip()
    subject = (request.form.get("subject") or "").strip()
    score_raw = (request.form.get("score") or "").strip()
    recorded_date = (request.form.get("recorded_date") or _ru_time.strftime("%Y-%m-%d")).strip()
    if not student_name or not subject or not score_raw:
        return jsonify({"ok": False, "error": "??? ?????????? ??? ? ???? ?????? ???."}), 400
    score_val = float(score_raw)
    conn = _ru_db()
    _ru_ensure_tables(conn)
    if grade_id_raw.isdigit():
        conn.execute(
            """
            UPDATE grades_records
            SET student_name = ?, student_username = ?, subject = ?, score = ?, recorded_date = ?
            WHERE id = ?
            """,
            (student_name, student_username, subject, score_val, recorded_date, int(grade_id_raw)),
        )
        gid = int(grade_id_raw)
    else:
        cur = conn.execute(
            """
            INSERT INTO grades_records
                (student_name, student_username, subject, score, recorded_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            (student_name, student_username, subject, score_val, recorded_date),
        )
        gid = cur.lastrowid
    conn.commit()
    row = conn.execute("SELECT * FROM grades_records WHERE id = ?", (gid,)).fetchone()
    conn.close()
    return jsonify({"ok": True, "grade": dict(row) if row else {"id": gid}})
# === RASA UNIFIED PANEL BLOCK END ===


# === RASA_AUTO_JOIN_GROUP_FIX ===
import re as _re_join

def _rasa_extract_join_token(raw_val: str) -> str:
    val = str(raw_val or "").strip().rstrip("/")
    if not val:
        return ""
    m = _re_join.search(r"/(?:groups/)?join/([^/?#]+)$", val, _re_join.I)
    return m.group(1) if m else val

def _rasa_find_group(conn, token: str):
    token = str(token or "").strip().rstrip("/")
    if "/join/" in token:
        token = token.split("/join/")[-1].split("?")[0].split("#")[0].strip("/")
    for tbl in ("study_groups", "groups"):
        try:
            cols = [r[1] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
        except Exception:
            continue
        if not cols:
            continue
        for col in ("invite_code", "code", "join_code", "slug"):
            if col in cols:
                try:
                    row = conn.execute(f"SELECT * FROM {tbl} WHERE CAST({col} AS TEXT) = ? LIMIT 1", (token,)).fetchone()
                    if row:
                        d = dict(row)
                        d["_table"] = tbl
                        return d
                except Exception:
                    pass
        if token.isdigit() and "id" in cols:
            try:
                row = conn.execute(f"SELECT * FROM {tbl} WHERE id = ? LIMIT 1", (int(token),)).fetchone()
                if row:
                    d = dict(row)
                    d["_table"] = tbl
                    return d
            except Exception:
                pass
    return None


def _rasa_add_member(conn, group_id: int, user_id: int, tbl_hint: str = ""):
    tables = ["study_group_members", "group_members"] if tbl_hint == "study_groups" else ["group_members", "study_group_members"]
    added = False
    for tbl in tables:
        try:
            cols = [r[1] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
        except Exception:
            continue
        if not cols:
            continue
        gid_col = "study_group_id" if ("study_group_id" in cols and tbl == "study_group_members") else ("group_id" if "group_id" in cols else None)
        uid_col = "user_id" if "user_id" in cols else ("student_id" if "student_id" in cols else None)
        if not gid_col or not uid_col:
            continue
        exists = conn.execute(
            f"SELECT 1 FROM {tbl} WHERE {gid_col} = ? AND {uid_col} = ? LIMIT 1",
            (group_id, user_id),
        ).fetchone()
        if not exists:
            if "group_role" in cols:
                conn.execute(f"INSERT INTO {tbl} ({gid_col}, {uid_col}, group_role) VALUES (?, ?, 'member')", (group_id, user_id))
            elif "role" in cols:
                conn.execute(f"INSERT INTO {tbl} ({gid_col}, {uid_col}, role) VALUES (?, ?, 'member')", (group_id, user_id))
            else:
                conn.execute(f"INSERT INTO {tbl} ({gid_col}, {uid_col}) VALUES (?, ?)", (group_id, user_id))
            conn.commit()
        added = True
    return added


@app.route("/api/rasa/groups/join", methods=["POST"])
@app.route("/api/rasa/group/join_by_link", methods=["POST"])
@app.route("/student/join-group", methods=["POST"])
def rasa_auto_join_group():
    if "user_id" not in session:
        return jsonify({"ok": False, "error": "ابتدا وارد شوید."}), 401
    data = request.get_json(silent=True) or request.form
    raw = data.get("link") or data.get("invite_code") or data.get("code") or data.get("group_code") or ""
    token = _rasa_extract_join_token(raw)
    if not token:
        return jsonify({"ok": False, "error": "کد یا لینک گروه نامعتبر است."}), 400
    conn = get_db()
    grp = _rasa_find_group(conn, token)
    if not grp:
        conn.close()
        return jsonify({"ok": False, "error": "گروهی با این کد یا لینک پیدا نشد."}), 404
    gid = int(grp["id"])
    ok = _rasa_add_member(conn, gid, int(session["user_id"]), grp.get("_table", ""))
    title = grp.get("name") or grp.get("title") or f"گروه {gid}"
    code = grp.get("invite_code") or grp.get("code") or token
    conn.close()
    if not ok:
        return jsonify({"ok": False, "error": "خطا در ثبت عضویت."}), 500
    return jsonify({"ok": True, "group": {"id": gid, "title": title, "invite_code": code}, "group_id": gid, "title": title})

@app.route("/groups/join/<token>", methods=["GET"])
def rasa_groups_join_redirect(token):
    tok = _rasa_extract_join_token(token)
    if "user_id" not in session:
        session["next_after_login"] = f"/groups/join/{tok}"
        return redirect("/auth")
    conn = get_db()
    grp = _rasa_find_group(conn, tok)
    if grp:
        _rasa_add_member(conn, int(grp["id"]), int(session["user_id"]))
    conn.close()
    return redirect("/student")



# === RASA_STAFF_STATUS_ROLE_FIX ===
@app.before_request
def _rasa_normalize_staff_status_request():
    if request.method != "POST":
        return
    p = (request.path or "").lower()
    if "status" not in p and "self" not in p and "staff" not in p:
        return
    sess_role = str(session.get("role") or "").strip().lower().replace(" ", "_")
    if sess_role in ("vice_principal", "vice-principal", "deputy", "principal", "admin"):
        # اگر فرم یا JSON نقش را معلم فرستاده، در درخواست‌های سمت سرور با نقش واقعی کاربر همگام می‌شود
        if request.form and request.form.get("role") == "teacher":
            mutable = request.form.copy()
            mutable["role"] = sess_role
            request._load_form_data = lambda: None
            request.form = mutable



# === RASA_STUDENT_API_AND_FONT_FIX ===
@app.route("/static/fonts/<path:fname>", methods=["GET"])
def rasa_font_fallback(fname):
    font_path = Path(app.static_folder or "static") / "fonts" / fname
    if font_path.exists() and font_path.is_file():
        return app.send_static_file(f"fonts/{fname}")
    return ("", 204)

def _rasa_table_cols(conn, table_name):
    try:
        return [r[1] for r in conn.execute(f"PRAGMA table_info({table_name})").fetchall()]
    except Exception:
        return []

@app.route("/api/rasa/student/groups", methods=["GET"])
def rasa_api_student_groups():
    if "user_id" not in session:
        return jsonify({"ok": False, "groups": [], "error": "unauthorized"}), 401
    uid = int(session["user_id"])
    conn = get_db()
    groups_out = []
    seen_ids = set()
    try:
        def _collect(g_tbl, m_tbl):
            g_cols = _rasa_table_cols(conn, g_tbl)
            m_cols = _rasa_table_cols(conn, m_tbl)
            if not g_cols or not m_cols:
                return
            u_col = "user_id" if "user_id" in m_cols else ("student_id" if "student_id" in m_cols else None)
            gid_col = "study_group_id" if ("study_group_id" in m_cols and g_tbl == "study_groups") else ("group_id" if "group_id" in m_cols else None)
            if not u_col or not gid_col:
                return
            rows = conn.execute(
                f"""
                SELECT DISTINCT g.*
                FROM {g_tbl} g
                JOIN {m_tbl} m ON m.{gid_col} = g.id
                WHERE m.{u_col} = ?
                ORDER BY g.id DESC
                """,
                (uid,),
            ).fetchall()
            for r in rows:
                d = dict(r)
                gid = d.get("id")
                key = f"{g_tbl}:{gid}"
                if key in seen_ids:
                    continue
                seen_ids.add(key)
                title = d.get("title") or d.get("name") or f"گروه {gid}"
                code = d.get("invite_code") or d.get("code") or str(gid)
                groups_out.append({
                    "id": gid,
                    "title": title,
                    "name": title,
                    "subject": d.get("subject") or "",
                    "invite_code": code,
                })

        _collect("study_groups", "study_group_members")
        _collect("study_groups", "group_members")
        _collect("groups", "group_members")
        _collect("groups", "study_group_members")
    except Exception:
        groups_out = []
    finally:
        conn.close()
    return jsonify({"ok": True, "groups": groups_out})

@app.route("/api/rasa/student/grades_summary", methods=["GET"])
def rasa_api_student_grades_summary():
    if "user_id" not in session:
        return jsonify({"ok": False, "items": [], "error": "unauthorized"}), 401
    uid = int(session["user_id"])
    conn = get_db()
    items = []
    avg_student = None
    avg_class = None
    pos_total = 0
    neg_total = 0
    try:
        for tbl in ("student_grades", "grades_records", "scores", "student_scores"):
            cols = _rasa_table_cols(conn, tbl)
            if not cols:
                continue
            stu_col = "student_id" if "student_id" in cols else ("user_id" if "user_id" in cols else None)
            if not stu_col:
                continue
            rows = conn.execute(f"SELECT * FROM {tbl} WHERE {stu_col} = ? ORDER BY id DESC", (uid,)).fetchall()
            for r in rows:
                d = dict(r)
                score = d.get("score") if d.get("score") is not None else d.get("grade")
                pos = int(d.get("positive_count") or d.get("positives") or 0)
                neg = int(d.get("negative_count") or d.get("negatives") or 0)
                pos_total += pos
                neg_total += neg
                items.append({
                    "subject": d.get("subject") or d.get("course_name") or d.get("title") or "درس",
                    "score": score,
                    "class_avg": d.get("class_avg"),
                    "positives": pos,
                    "negatives": neg,
                    "final_score": d.get("final_score") if d.get("final_score") is not None else score,
                    "created_at": d.get("created_at") or d.get("date") or "",
                })
            if items:
                break
        numeric_scores = [float(x["score"]) for x in items if x.get("score") is not None and str(x["score"]).replace(".", "", 1).isdigit()]
        if numeric_scores:
            avg_student = round(sum(numeric_scores) / len(numeric_scores), 2)
    except Exception:
        items = []
    finally:
        conn.close()

    level_label = "در حال بررسی"
    if avg_student is not None:
        if avg_student >= 17:
            level_label = "عالی"
        elif avg_student < 12:
            level_label = "نیاز به پیگیری"
        else:
            level_label = "متوسط"

    return jsonify({
        "ok": True,
        "student_avg": avg_student,
        "class_avg": avg_class,
        "positives_total": pos_total,
        "negatives_total": neg_total,
        "final_score": avg_student,
        "items": items,
        "analysis": {
            "level_label": level_label,
            "strengths": [],
            "weaknesses": [],
        },
    })



# === RASA_JOIN_VIEW_OVERRIDE ===
@app.before_request
def _rasa_force_join_handler():
    if request.method == "POST" and request.path in ("/api/rasa/groups/join", "/api/rasa/group/join_by_link"):
        endpoint = app.view_functions.get("rasa_auto_join_group")
        if endpoint and request.endpoint != "rasa_auto_join_group":
            return endpoint()



# === RASA_DIRECT_JOIN_LINK_FIX ===
@app.route("/join/<path:token>", methods=["GET"])
def rasa_direct_join_page(token):
    tok = _rasa_extract_join_token(token)
    if "user_id" not in session:
        session["next_after_login"] = f"/join/{tok}"
        return redirect("/auth")
    conn = get_db()
    grp = _rasa_find_group(conn, tok)
    if grp:
        _rasa_add_member(conn, int(grp["id"]), int(session["user_id"]), grp.get("_table", ""))
    conn.close()
    return redirect("/student" + ("" if grp else "?join_error=invalid"))

@app.before_request
def _rasa_intercept_groups_join_get():
    if request.method == "GET" and request.path.startswith("/groups/join/"):
        tok = _rasa_extract_join_token(request.path)
        if "user_id" not in session:
            session["next_after_login"] = f"/join/{tok}"
            return redirect("/auth")
        conn = get_db()
        grp = _rasa_find_group(conn, tok)
        if grp:
            _rasa_add_member(conn, int(grp["id"]), int(session["user_id"]), grp.get("_table", ""))
        conn.close()
        return redirect("/student" + ("" if grp else "?join_error=invalid"))



# === RASA_ADD_MEMBER_API ===
def _rasa_fetch_manageable_groups(conn, uid: int, role: str):
    groups = []
    seen = set()
    for tbl in ("study_groups", "groups"):
        cols = _rasa_table_cols(conn, tbl)
        if not cols:
            continue
        if role in ("admin", "principal", "vice_principal", "deputy"):
            rows = conn.execute(f"SELECT * FROM {tbl} ORDER BY id DESC").fetchall()
        else:
            owner_conds = []
            params = []
            for c in ("teacher_id", "created_by", "user_id"):
                if c in cols:
                    owner_conds.append(f"{c} = ?")
                    params.append(uid)
            if not owner_conds:
                rows = conn.execute(f"SELECT * FROM {tbl} ORDER BY id DESC").fetchall()
            else:
                rows = conn.execute(
                    f"SELECT * FROM {tbl} WHERE " + " OR ".join(owner_conds) + " ORDER BY id DESC",
                    tuple(params),
                ).fetchall()
        for r in rows:
            d = dict(r)
            gid = d.get("id")
            key = f"{tbl}:{gid}"
            if key in seen:
                continue
            seen.add(key)
            title = d.get("title") or d.get("name") or f"گروه {gid}"
            groups.append({
                "id": gid,
                "title": title,
                "name": title,
                "invite_code": d.get("invite_code") or d.get("code") or str(gid),
                "source_table": tbl,
            })
    return groups

@app.route("/api/rasa/groups/manageable", methods=["GET"])
def rasa_api_manageable_groups():
    if "user_id" not in session:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    role = str(session.get("role") or "").lower()
    uid = int(session["user_id"])
    conn = get_db()
    try:
        groups = _rasa_fetch_manageable_groups(conn, uid, role)
        u_cols = _rasa_table_cols(conn, "users")
        users = []
        if u_cols:
            sel = [c for c in ("id", "username", "display_name", "full_name", "role") if c in u_cols]
            rows = conn.execute(f"SELECT {', '.join(sel)} FROM users ORDER BY id DESC LIMIT 300").fetchall()
            for r in rows:
                ud = dict(r)
                users.append({
                    "id": ud.get("id"),
                    "username": ud.get("username") or "",
                    "display_name": ud.get("display_name") or ud.get("full_name") or ud.get("username") or f"کاربر {ud.get('id')}",
                    "role": ud.get("role") or "",
                })
        return jsonify({"ok": True, "groups": groups, "users": users})
    finally:
        conn.close()

@app.route("/api/rasa/group/<int:group_id>/add_member", methods=["POST"])
@app.route("/api/rasa/groups/<int:group_id>/members", methods=["POST"])
def rasa_api_group_add_member(group_id):
    if "user_id" not in session:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    role = str(session.get("role") or "").lower()
    if role not in ("teacher", "admin", "principal", "vice_principal", "deputy"):
        return jsonify({"ok": False, "error": "دسترسی غیرمجاز برای افزودن عضو."}), 403

    payload = request.get_json(silent=True) or {}
    raw_user = (
        payload.get("user_id")
        or payload.get("identifier")
        or payload.get("username")
        or request.form.get("user_id")
        or request.form.get("identifier")
        or request.form.get("username")
        or ""
    )
    member_role = str(payload.get("group_role") or request.form.get("group_role") or "member").strip() or "member"
    ident = str(raw_user).strip()
    if not ident:
        return jsonify({"ok": False, "error": "شناسه یا نام کاربری عضو را وارد کنید."}), 400

    conn = get_db()
    try:
        grp = _rasa_find_group(conn, str(group_id))
        if not grp:
            return jsonify({"ok": False, "error": "گروه پیدا نشد."}), 404

        u_cols = _rasa_table_cols(conn, "users")
        user_row = None
        if ident.isdigit() and "id" in u_cols:
            user_row = conn.execute("SELECT * FROM users WHERE id = ? LIMIT 1", (int(ident),)).fetchone()
        if not user_row and "username" in u_cols:
            user_row = conn.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?) LIMIT 1", (ident,)).fetchone()
        if not user_row:
            return jsonify({"ok": False, "error": "کاربری با این شناسه یا نام کاربری پیدا نشد."}), 404

        target_uid = int(dict(user_row)["id"])
        added = _rasa_add_member(conn, int(grp["id"]), target_uid, grp.get("_table", ""))
        if not added:
            return jsonify({"ok": False, "error": "ثبت عضو در جدول اعضا انجام نشد."}), 500

        # همگام‌سازی نقش در صورت وجود ستون group_role
        for tbl in ("study_group_members", "group_members"):
            cols = _rasa_table_cols(conn, tbl)
            if "group_role" in cols:
                gid_col = "study_group_id" if ("study_group_id" in cols and tbl == "study_group_members") else ("group_id" if "group_id" in cols else None)
                uid_col = "user_id" if "user_id" in cols else ("student_id" if "student_id" in cols else None)
                if gid_col and uid_col:
                    conn.execute(
                        f"UPDATE {tbl} SET group_role = ? WHERE {gid_col} = ? AND {uid_col} = ?",
                        (member_role, int(grp["id"]), target_uid),
                    )
        conn.commit()
        ud = dict(user_row)
        return jsonify({
            "ok": True,
            "group_id": int(grp["id"]),
            "member": {
                "id": target_uid,
                "username": ud.get("username") or "",
                "display_name": ud.get("display_name") or ud.get("full_name") or ud.get("username") or str(target_uid),
                "group_role": member_role,
            },
        })
    finally:
        conn.close()


# removed duplicate app.run

    import os
import time
import sqlite3
from werkzeug.utils import secure_filename

RASA_UPLOAD_DIR = os.path.join("static", "uploads", "group_media")


def _rasa_db_conn():
    if "get_db" in globals() and callable(globals()["get_db"]):
        conn = globals()["get_db"]()
    else:
        conn = sqlite3.connect("rasa.db")
    conn.row_factory = sqlite3.Row
    return conn


def _rasa_ensure_all_tables(conn):
    os.makedirs(RASA_UPLOAD_DIR, exist_ok=True)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS study_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT DEFAULT '',
            invite_code TEXT DEFAULT '',
            group_link TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER DEFAULT 0,
            sender_name TEXT DEFAULT 'ع©ط§ط±ط¨ط±',
            sender_role TEXT DEFAULT 'teacher',
            msg_type TEXT DEFAULT 'text',
            content TEXT DEFAULT '',
            media_url TEXT DEFAULT '',
            media_name TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pv_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER DEFAULT 0,
            sender_name TEXT DEFAULT 'ع©ط§ط±ط¨ط±',
            sender_role TEXT DEFAULT 'teacher',
            receiver_id INTEGER NOT NULL,
            msg_type TEXT DEFAULT 'text',
            content TEXT DEFAULT '',
            media_url TEXT DEFAULT '',
            media_name TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS grades_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            student_username TEXT DEFAULT '',
            subject TEXT NOT NULL,
            score REAL NOT NULL,
            recorded_date TEXT DEFAULT ''
        )
    """)
    conn.commit()


def _rasa_save_upload(f_obj):
    if not f_obj or not getattr(f_obj, "filename", ""):
        return "", ""
    os.makedirs(RASA_UPLOAD_DIR, exist_ok=True)
    orig_name = f_obj.filename
    safe_name = secure_filename(orig_name) or "file.bin"
    stored_name = f"{int(time.time() * 1000)}_{safe_name}"
    full_path = os.path.join(RASA_UPLOAD_DIR, stored_name)
    f_obj.save(full_path)
    return "/" + full_path.replace("\\", "/"), orig_name

# @app.route("/api/rasa/student/grades_summary", methods=["GET"])
# def ru_student_grades_summary():
#     conn = _ru_db()
#     try:
#         _ru_ensure_student_tables(conn)
#         uid = _ru_current_user_id(conn)
# 
#         grades = [dict(r) for r in conn.execute(
#             "SELECT subject, score, recorded_date FROM student_grades WHERE student_id = ? ORDER BY id DESC",
#             (uid,),
#         ).fetchall()]
# 
#         disc_rows = [dict(r) for r in conn.execute(
#             "SELECT kind, points, note, created_at FROM discipline_records WHERE student_id = ? ORDER BY id DESC",
#             (uid,),
#         ).fetchall()]
# 
#         total_pos = 0.0
#         total_neg = 0.0
#         for d in disc_rows:
#             kind = (d.get("kind") or "").strip()
#             pts = float(d.get("points") or 0)
#             if kind in ("ظ…ط«ط¨طھ", "positive", "+"):
#                 total_pos += abs(pts)
#             elif kind in ("ظ…ظ†ظپغŒ", "negative", "-"):
#                 total_neg += abs(pts)
# 
#         by_subject = {}
#         scores = []
#         for g in grades:
#             subj = (g.get("subject") or "ط¹ظ…ظˆظ…غŒ").strip()
#             sc = float(g.get("score") or 0)
#             scores.append(sc)
#             by_subject[subj] = {
#                 "subject": subj,
#                 "score": sc,
#                 "positive": 0.0,
#                 "negative": 0.0,
#                 "final_score": sc,
#                 "recorded_date": g.get("recorded_date") or "",
#             }
# 
#         if not by_subject and (total_pos or total_neg):
#             by_subject["ط§ظ†ط¶ط¨ط§ط·غŒ / ط¹ظ…ظˆظ…غŒ"] = {
#                 "subject": "ط§ظ†ط¶ط¨ط§ط·غŒ / ط¹ظ…ظˆظ…غŒ",
#                 "score": 0.0,
#                 "positive": total_pos,
#                 "negative": total_neg,
#                 "final_score": round(total_pos - total_neg, 2),
#                 "recorded_date": disc_rows[0].get("created_at") or "",
#             }
#         elif by_subject:
#             first_key = next(iter(by_subject))
#             by_subject[first_key]["positive"] = round(total_pos, 2)
#             by_subject[first_key]["negative"] = round(total_neg, 2)
#             by_subject[first_key]["final_score"] = round(
#                 max(0.0, min(20.0, by_subject[first_key]["score"] + total_pos - total_neg)), 2
#             )
# 
#         avg_score = round(sum(scores) / len(scores), 2) if scores else None
#         net_delta = round(total_pos - total_neg, 2)
#         final_score = (
#             round(max(0.0, min(20.0, (avg_score if avg_score is not None else 0.0) + net_delta)), 2)
#             if (avg_score is not None or total_pos or total_neg)
#             else None
#         )
# 
#         # طھط­ظ„غŒظ„ ظ‡ظˆط´ظ…ظ†ط¯ ظ†ظ…ط±ط§طھ
#         rows_list = list(by_subject.values())
#         strong_subjects = [r["subject"] for r in rows_list if r["score"] >= 17]
#         weak_subjects = [r["subject"] for r in rows_list if r["score"] < 14]
#         sorted_by_score = sorted(rows_list, key=lambda x: x["score"])
# 
#         best_subject = sorted_by_score[-1]["subject"] if sorted_by_score else None
#         lowest_subject = sorted_by_score[0]["subject"] if sorted_by_score else None
# 
#         if avg_score is None:
#             level_label = "ط¯ط± ط§ظ†طھط¸ط§ط± ط«ط¨طھ ظ†ظ…ط±ظ‡"
#             headline = "ظ‡ظ†ظˆط² ظ†ظ…ط±ظ‡ ط¯ط±ط³غŒ ط¨ط±ط§غŒ طھط­ظ„غŒظ„ ط¯ظ‚غŒظ‚ ط«ط¨طھ ظ†ط´ط¯ظ‡ ط§ط³طھ."
#         elif avg_score >= 18:
#             level_label = "ط¹ط§ظ„غŒ"
#             headline = "ط¹ظ…ظ„ع©ط±ط¯ ط¯ط±ط³غŒ ط´ظ…ط§ ط¨ط³غŒط§ط± ط®ظˆط¨ ظˆ ظ¾ط§غŒط¯ط§ط± ط§ط³طھ."
#         elif avg_score >= 15:
#             level_label = "ظ‚ط§ط¨ظ„ ظ‚ط¨ظˆظ„"
#             headline = "ظˆط¶ط¹غŒطھ ع©ظ„غŒ ط®ظˆط¨ ط§ط³طھط› ط¨ط§ طھظ…ط±ع©ط² ط±ظˆغŒ ط¯ط±ظˆط³ ظ¾ط§غŒغŒظ†â€Œطھط± ظ…غŒâ€Œطھظˆط§ظ†غŒط¯ ط¨ظ‡ طھط±ط§ط² ط¹ط§ظ„غŒ ط¨ط±ط³غŒط¯."
#         else:
#             level_label = "ظ†غŒط§ط² ط¨ظ‡ ظ¾غŒع¯غŒط±غŒ"
#             headline = "ظ…غŒط§ظ†ع¯غŒظ† ظ†ظ…ط±ط§طھ ظ¾ط§غŒغŒظ†â€Œطھط± ط§ط² ط­ط¯ ظ…ط·ظ„ظˆط¨ ط§ط³طھ ظˆ ظ†غŒط§ط² ط¨ظ‡ ط¨ط±ظ†ط§ظ…ظ‡â€Œط±غŒط²غŒ ع©ظˆطھط§ظ‡â€Œظ…ط¯طھ ط¯ط§ط±ط¯."
# 
#         if net_delta > 0:
#             discipline_note = f"طھط±ط§ط² ظ…ط«ط¨طھ/ظ…ظ†ظپغŒ ط´ظ…ط§ ظ…ط«ط¨طھ ط§ط³طھ (+{net_delta}) ظˆ ط¨ظ‡ ط¨ظ‡ط¨ظˆط¯ ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ ع©ظ…ع© ع©ط±ط¯ظ‡ ط§ط³طھ."
#         elif net_delta < 0:
#             discipline_note = f"طھط±ط§ط² ظ…ط«ط¨طھ/ظ…ظ†ظپغŒ ظ…ظ†ظپغŒ ط§ط³طھ ({net_delta}) ظˆ ط§ط² ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ ط´ظ…ط§ ع©ظ… ع©ط±ط¯ظ‡ ط§ط³طھ."
#         else:
#             discipline_note = "طھط±ط§ط² ظ…ط«ط¨طھ ظˆ ظ…ظ†ظپغŒ ط¯ط± ظˆط¶ط¹غŒطھ ط®ظ†ط«غŒ ط§ط³طھ."
# 
#         recommendations = []
#         if weak_subjects:
#             recommendations.append("ط§ظˆظ„ظˆغŒطھ ظ…ط±ظˆط± ظ‡ظپطھع¯غŒ ط±ط§ ط±ظˆغŒ ط§غŒظ† ط¯ط±ظˆط³ ط¨ع¯ط°ط§ط±غŒط¯: " + "طŒ ".join(weak_subjects) + ".")
#         elif lowest_subject:
#             recommendations.append(f"ط¨ط±ط§غŒ طھط«ط¨غŒطھ ط§ظ…طھغŒط§ط²طŒ ط±ظˆغŒ ط¯ط±ط³ آ«{lowest_subject}آ» طھظ…ط±غŒظ† طھط´ط±غŒط­غŒ ط¨غŒط´طھط±غŒ ط§ظ†ط¬ط§ظ… ط¯ظ‡غŒط¯.")
#         if total_neg > total_pos:
#             recommendations.append("ط¹ظ„طھ ط«ط¨طھ ظ…ظ†ظپغŒâ€Œظ‡ط§ ط±ط§ ط¯ط± ع¯ط±ظˆظ‡ ط¨ط§ ط¯ط¨غŒط± ط¨ط±ط±ط³غŒ ع©ظ†غŒط¯ طھط§ ط§ط«ط± ع©ط§ظ‡ظ†ط¯ظ‡ ط±ظˆغŒ ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ ظ…طھظˆظ‚ظپ ط´ظˆط¯.")
#         elif total_pos > 0:
#             recommendations.append("ط±ظˆظ†ط¯ ظ…ط´ط§ط±ع©طھ ظˆ ظ…ط«ط¨طھâ€Œظ‡ط§غŒ ع©ظ„ط§ط³غŒ ط±ط§ ط­ظپط¸ ع©ظ†غŒط¯ طھط§ ط­ط§ط´غŒظ‡ ط§ظ…ظ†غŒطھ ظ†ظ…ط±ظ‡ ط¨ط§ظ„ط§ ط¨ظ…ط§ظ†ط¯.")
#         if not recommendations:
#             recommendations.append("ظ¾ط³ ط§ط² ط«ط¨طھ ط§ظˆظ„غŒظ† ظ†ظ…ط±ظ‡ ظˆ ظ…ظˆط§ط±ط¯ ط§ظ†ط¶ط¨ط§ط·غŒطŒ ظ¾غŒط´ظ†ظ‡ط§ط¯ظ‡ط§غŒ ط§ط®طھطµط§طµغŒ ظپط¹ط§ظ„ ظ…غŒâ€Œط´ظˆظ†ط¯.")
# 
#         return jsonify({
#             "ok": True,
#             "rows": rows_list,
#             "summary": {
#                 "avg_score": avg_score,
#                 "total_positive": round(total_pos, 2),
#                 "total_negative": round(total_neg, 2),
#                 "final_score": final_score,
#             },
#             "analysis": {
#                 "level_label": level_label,
#                 "headline": headline,
#                 "discipline_note": discipline_note,
#                 "best_subject": best_subject,
#                 "lowest_subject": lowest_subject,
#                 "strong_subjects": strong_subjects,
#                 "weak_subjects": weak_subjects,
#                 "recommendations": recommendations,
#             },
#         })
#     finally:
#         conn.close()
# 
#         import re
# import sqlite3
# from flask import request, jsonify, session
# 
# 
# def _ru_ensure_student_tables(conn):
#     conn.execute("""
#         CREATE TABLE IF NOT EXISTS study_group_members (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             group_id INTEGER NOT NULL,
#             user_id INTEGER NOT NULL,
#             joined_at TEXT,
#             UNIQUE(group_id, user_id)
#         )
#     """)
#     conn.execute("""
#         CREATE TABLE IF NOT EXISTS student_grades (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             student_id INTEGER NOT NULL,
#             student_name TEXT DEFAULT '',
#             subject TEXT NOT NULL,
#             score REAL NOT NULL,
#             recorded_date TEXT DEFAULT ''
#         )
#     """)
#     conn.execute("""
#         CREATE TABLE IF NOT EXISTS discipline_records (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             student_id INTEGER NOT NULL,
#             student_name TEXT DEFAULT '',
#             kind TEXT NOT NULL,
#             points REAL NOT NULL DEFAULT 1,
#             note TEXT DEFAULT '',
#             created_at TEXT DEFAULT ''
#         )
#     """)
#     conn.commit()
# 
# 
# def _ru_extract_invite_code(raw_link_or_code):
#     s = (raw_link_or_code or "").strip()
#     if not s:
#         return "", None
#     m_id = re.search(r"[#&]group=(\d+)", s)
#     if m_id:
#         return "", int(m_id.group(1))
#     m_code = re.search(r"/(?:join|join-group)/([A-Za-z0-9_-]+)", s)
#     if m_code:
#         return m_code.group(1), None
#     return s.split("?")[0].rstrip("/").split("/")[-1], None
# 
# 
# def _ru_current_user_id(conn):
#     for k in ("user_id", "rasa_user_id", "student_id", "uid", "id"):
#         v = session.get(k)
#         if v is not None and str(v).strip().isdigit() and int(v) > 0:
#             return int(v)
#     row = conn.execute("SELECT id FROM users ORDER BY id ASC LIMIT 1").fetchone()
#     return int(row[0]) if row else 1
# 
# 
@app.route("/api/rasa/group/join_by_link", methods=["POST"])
def ru_group_join_by_link():
    raw = (
        (request.get_json(silent=True) or {}).get("link")
        if request.is_json
        else (request.form.get("link") or request.form.get("invite_code") or "")
    ).strip()
    code, explicit_gid = _ru_extract_invite_code(raw)
    if not code and not explicit_gid:
        return jsonify({"ok": False, "error": "ظ„غŒظ†ع© غŒط§ ع©ط¯ ط¯ط¹ظˆطھ ع¯ط±ظˆظ‡ ط±ط§ ظˆط§ط±ط¯ ع©ظ†غŒط¯."}), 400

    conn = _ru_db()
    try:
        conn.execute("PRAGMA busy_timeout = 15000")
        _ru_ensure_tables(conn)
        _ru_ensure_student_tables(conn)
        uid = _ru_current_user_id(conn)

        grp = None
        if explicit_gid:
            grp = conn.execute("SELECT * FROM study_groups WHERE id = ?", (explicit_gid,)).fetchone()
        if not grp and code:
            grp = conn.execute(
                "SELECT * FROM study_groups WHERE invite_code = ? OR group_link LIKE ?",
                (code, f"%/{code}"),
            ).fetchone()

        if not grp:
            return jsonify({"ok": False, "error": "ع¯ط±ظˆظ‡غŒ ط¨ط§ ط§غŒظ† ظ„غŒظ†ع© غŒط§ ع©ط¯ ظ¾غŒط¯ط§ ظ†ط´ط¯."}), 404

        row_dict = dict(grp) if isinstance(grp, sqlite3.Row) else {}
        gid = int(row_dict.get("id") or grp[0])
        joined_at = _ru_time.strftime("%Y-%m-%d %H:%M")

        conn.execute(
            "INSERT OR IGNORE INTO study_group_members (group_id, user_id, joined_at) VALUES (?, ?, ?)",
            (gid, uid, joined_at),
        )
        conn.commit()

        title = row_dict.get("title") or row_dict.get("name") or f"ع¯ط±ظˆظ‡ {gid}"
        inv_code = row_dict.get("invite_code") or code or ""
        g_link = row_dict.get("group_link") or (f"/join/{inv_code}" if inv_code else "")

        return jsonify({
            "ok": True,
            "group": {
                "id": gid,
                "title": title,
                "subject": row_dict.get("subject") or "",
                "invite_code": inv_code,
                "group_link": g_link,
            },
        })
    finally:
        conn.close()


@app.route("/api/rasa/student/groups", methods=["GET"])
def ru_student_groups():
    conn = _ru_db()
    try:
        _ru_ensure_tables(conn)
        _ru_ensure_student_tables(conn)
        uid = _ru_current_user_id(conn)

        role_fa = {
            "teacher": "معلم",
            "principal": "مدیر",
            "vice_principal": "معاون",
            "deputy": "معاون",
            "admin": "مدیر سامانه",
        }

        rows = conn.execute("""
            SELECT
                g.*,
                COALESCE(u_creator.display_name, u_creator.username, u_staff.display_name, u_staff.username, 'کادر مدرسه') AS inviter_name,
                COALESCE(u_creator.role, u_staff.role, '') AS inviter_role
            FROM study_groups g
            INNER JOIN study_group_members m ON m.group_id = g.id
            LEFT JOIN users u_creator
                ON u_creator.id = COALESCE(g.created_by, g.teacher_id)
            LEFT JOIN users u_staff
                ON u_staff.id = (
                    SELECT m2.user_id
                    FROM study_group_members m2
                    JOIN users u2 ON u2.id = m2.user_id
                    WHERE m2.group_id = g.id
                      AND m2.user_id != ?
                      AND u2.role != 'student'
                    ORDER BY m2.id ASC
                    LIMIT 1
                )
            WHERE m.user_id = ?
            GROUP BY g.id
            ORDER BY g.id DESC
        """, (uid, uid)).fetchall()

        groups = []
        for r in rows:
            d = dict(r)
            role_key = (d.get("inviter_role") or "").lower()
            title = d.get("title") or d.get("name") or f"گروه {d.get('id')}"
            groups.append({
                "id": d.get("id"),
                "name": d.get("name") or title,
                "title": title,
                "subject": d.get("subject") or "",
                "invite_code": d.get("invite_code") or "",
                "group_link": d.get("group_link") or "",
                "added_by_name": d.get("inviter_name") or "کادر مدرسه",
                "added_by_role": role_key,
                "added_by_role_fa": role_fa.get(role_key, ""),
            })
        return jsonify({"ok": True, "groups": groups})
    finally:
        conn.close()
@app.route("/api/rasa/student/grades_summary", methods=["GET"])
def ru_student_grades_summary():
    conn = _ru_db()
    try:
        _ru_ensure_student_tables(conn)
        uid = _ru_current_user_id(conn)

        grades = [dict(r) for r in conn.execute(
            "SELECT subject, score, recorded_date FROM student_grades WHERE student_id = ? ORDER BY id DESC",
            (uid,),
        ).fetchall()]

        class_rows = conn.execute(
            "SELECT subject, AVG(score) AS avg_score FROM student_grades GROUP BY subject"
        ).fetchall()
        class_avg_map = {
            (r["subject"] or "ط¹ظ…ظˆظ…غŒ").strip(): round(float(r["avg_score"] or 0), 2)
            for r in class_rows
        }

        disc_rows = [dict(r) for r in conn.execute(
            "SELECT kind, points, note, created_at FROM discipline_records WHERE student_id = ? ORDER BY id DESC",
            (uid,),
        ).fetchall()]

        total_pos = 0.0
        total_neg = 0.0
        for d in disc_rows:
            kind = (d.get("kind") or "").strip()
            pts = float(d.get("points") or 0)
            if kind in ("ظ…ط«ط¨طھ", "positive", "+"):
                total_pos += abs(pts)
            elif kind in ("ظ…ظ†ظپغŒ", "negative", "-"):
                total_neg += abs(pts)

        by_subject = {}
        scores = []
        class_scores = []
        for g in grades:
            subj = (g.get("subject") or "ط¹ظ…ظˆظ…غŒ").strip()
            sc = float(g.get("score") or 0)
            c_avg = class_avg_map.get(subj, sc)
            scores.append(sc)
            class_scores.append(c_avg)
            by_subject[subj] = {
                "subject": subj,
                "score": sc,
                "class_avg": c_avg,
                "positive": 0.0,
                "negative": 0.0,
                "final_score": sc,
                "recorded_date": g.get("recorded_date") or "",
            }

        if not by_subject and (total_pos or total_neg):
            by_subject["ط§ظ†ط¶ط¨ط§ط·غŒ / ط¹ظ…ظˆظ…غŒ"] = {
                "subject": "ط§ظ†ط¶ط¨ط§ط·غŒ / ط¹ظ…ظˆظ…غŒ",
                "score": 0.0,
                "class_avg": None,
                "positive": total_pos,
                "negative": total_neg,
                "final_score": round(total_pos - total_neg, 2),
                "recorded_date": disc_rows[0].get("created_at") or "",
            }
        elif by_subject:
            first_key = next(iter(by_subject))
            by_subject[first_key]["positive"] = round(total_pos, 2)
            by_subject[first_key]["negative"] = round(total_neg, 2)
            by_subject[first_key]["final_score"] = round(
                max(0.0, min(20.0, by_subject[first_key]["score"] + total_pos - total_neg)), 2
            )

        avg_score = round(sum(scores) / len(scores), 2) if scores else None
        class_avg_score = round(sum(class_scores) / len(class_scores), 2) if class_scores else None
        net_delta = round(total_pos - total_neg, 2)
        final_score = (
            round(max(0.0, min(20.0, (avg_score if avg_score is not None else 0.0) + net_delta)), 2)
            if (avg_score is not None or total_pos or total_neg)
            else None
        )

        rows_list = list(by_subject.values())
        strong_subjects = []
        weak_subjects = []
        for r in rows_list:
            if r["class_avg"] is None:
                continue
            if r["score"] >= 17 or r["score"] >= r["class_avg"] + 1.5:
                strong_subjects.append(r["subject"])
            if r["score"] < 14 or r["score"] < r["class_avg"] - 1.5:
                weak_subjects.append(r["subject"])

        strengths_text = (
            "ط¯ط± ط¯ط±ط³â€Œظ‡ط§غŒ " + "طŒ ".join(strong_subjects) + " ط¹ظ…ظ„ع©ط±ط¯ ط´ظ…ط§ ظ‚ظˆغŒâ€Œطھط± ط§ط² ظ…غŒط§ظ†ع¯غŒظ† ع©ظ„ط§ط³ غŒط§ ط¯ط± ط³ط·ط­ ط¹ط§ظ„غŒ ط§ط³طھ."
            if strong_subjects
            else "ظ‡ظ†ظˆط² ط¯ط±ط³غŒ ط¨ظ‡â€Œط¹ظ†ظˆط§ظ† ظ†ظ‚ط·ظ‡ ظ‚ظˆطھ ط¨ط±ط¬ط³طھظ‡ ط«ط¨طھ ظ†ط´ط¯ظ‡ ط§ط³طھ."
        )
        weaknesses_text = (
            "ط¯ط± ط¯ط±ط³â€Œظ‡ط§غŒ " + "طŒ ".join(weak_subjects) + " ظ†غŒط§ط² ط¨ظ‡ طھظ…ط±غŒظ† ظˆ ظ¾غŒع¯غŒط±غŒ ط¨غŒط´طھط±غŒ ط¯ط§ط±غŒط¯ (ظ¾ط§غŒغŒظ†â€Œطھط± ط§ط² ظ…غŒط§ظ†ع¯غŒظ† ع©ظ„ط§ط³ غŒط§ ط²غŒط± غ±غ´)."
            if weak_subjects
            else "ط¯ط± ظ‡غŒع† ط¯ط±ط³غŒ ط§ظپطھ ع†ط´ظ…ع¯غŒط± غŒط§ ظپط§طµظ„ظ‡ ظ…ظ†ظپغŒ ط¬ط¯غŒ ظ†ط³ط¨طھ ط¨ظ‡ ع©ظ„ط§ط³ ط¯غŒط¯ظ‡ ظ†ظ…غŒâ€Œط´ظˆط¯."
        )

        if avg_score is None:
            level_label = "ط¯ط± ط§ظ†طھط¸ط§ط± ط«ط¨طھ ظ†ظ…ط±ظ‡"
            headline = "ظ‡ظ†ظˆط² ظ†ظ…ط±ظ‡ ط¯ط±ط³غŒ ط¨ط±ط§غŒ طھط­ظ„غŒظ„ ط¯ظ‚غŒظ‚ ط«ط¨طھ ظ†ط´ط¯ظ‡ ط§ط³طھ."
        elif class_avg_score is not None and avg_score >= class_avg_score + 1:
            level_label = "ط¹ط§ظ„غŒ"
            headline = f"ظ…غŒط§ظ†ع¯غŒظ† ط´ظ…ط§ ({avg_score}) ط¨ط§ظ„ط§طھط± ط§ط² ظ…غŒط§ظ†ع¯غŒظ† ع©ظ„ط§ط³ ({class_avg_score}) ط§ط³طھ."
        elif avg_score >= 15:
            level_label = "ظ‚ط§ط¨ظ„ ظ‚ط¨ظˆظ„"
            headline = "ظˆط¶ط¹غŒطھ ع©ظ„غŒ ط´ظ…ط§ ظ‚ط§ط¨ظ„ ظ‚ط¨ظˆظ„ ط§ط³طھط› ط¨ط§ طھظ…ط±ع©ط² ط±ظˆغŒ ط¯ط±ظˆط³ ط¶ط¹غŒظپâ€Œطھط± ظپط§طµظ„ظ‡ ط±ط§ ع©ظ… ع©ظ†غŒط¯."
        else:
            level_label = "ظ†غŒط§ط² ط¨ظ‡ ظ¾غŒع¯غŒط±غŒ"
            headline = "ظ…غŒط§ظ†ع¯غŒظ† ظ†ظ…ط±ط§طھ ط´ظ…ط§ ظ¾ط§غŒغŒظ†â€Œطھط± ط§ط² ط­ط¯ ظ…ط·ظ„ظˆط¨ ط§ط³طھ ظˆ ظ†غŒط§ط² ط¨ظ‡ ط¨ط±ظ†ط§ظ…ظ‡â€Œط±غŒط²غŒ ط¯ط§ط±ط¯."

        if net_delta > 0:
            discipline_note = f"طھط±ط§ط² ظ…ط«ط¨طھ/ظ…ظ†ظپغŒ ط´ظ…ط§ ظ…ط«ط¨طھ ط§ط³طھ (+{net_delta}) ظˆ ط¨ظ‡ ط¨ظ‡ط¨ظˆط¯ ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ ع©ظ…ع© ع©ط±ط¯ظ‡ ط§ط³طھ."
        elif net_delta < 0:
            discipline_note = f"طھط±ط§ط² ظ…ط«ط¨طھ/ظ…ظ†ظپغŒ ظ…ظ†ظپغŒ ط§ط³طھ ({net_delta}) ظˆ ط§ط² ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ ط´ظ…ط§ ع©ظ… ع©ط±ط¯ظ‡ ط§ط³طھ."
        else:
            discipline_note = "طھط±ط§ط² ظ…ط«ط¨طھ ظˆ ظ…ظ†ظپغŒ ط¯ط± ظˆط¶ط¹غŒطھ ط®ظ†ط«غŒ ط§ط³طھ."

        recommendations = []
        if weak_subjects:
            recommendations.append("ط§ظˆظ„ظˆغŒطھ ظ…ط±ظˆط± ظ‡ظپطھع¯غŒ ط±ط§ ط±ظˆغŒ ط§غŒظ† ط¯ط±ظˆط³ ط¨ع¯ط°ط§ط±غŒط¯: " + "طŒ ".join(weak_subjects) + ".")
        if total_neg > total_pos:
            recommendations.append("ط¹ظ„طھ ط«ط¨طھ ظ…ظ†ظپغŒâ€Œظ‡ط§ ط±ط§ ط¯ط± ع¯ط±ظˆظ‡ ط¨ط§ ط¯ط¨غŒط± ط¨ط±ط±ط³غŒ ع©ظ†غŒط¯ طھط§ ط§ط«ط± ع©ط§ظ‡ظ†ط¯ظ‡ ط±ظˆغŒ ظ†ظ…ط±ظ‡ ظ†ظ‡ط§غŒغŒ ظ…طھظˆظ‚ظپ ط´ظˆط¯.")
        elif total_pos > 0:
            recommendations.append("ط±ظˆظ†ط¯ ظ…ط´ط§ط±ع©طھ ظˆ ظ…ط«ط¨طھâ€Œظ‡ط§غŒ ع©ظ„ط§ط³غŒ ط±ط§ ط­ظپط¸ ع©ظ†غŒط¯.")
        if not recommendations:
            recommendations.append("ظ¾ط³ ط§ط² ط«ط¨طھ ظ†ظ…ط±ط§طھ ط¨غŒط´طھط±طŒ ظ¾غŒط´ظ†ظ‡ط§ط¯ظ‡ط§غŒ ط¯ظ‚غŒظ‚â€Œطھط± ظ†ظ…ط§غŒط´ ط¯ط§ط¯ظ‡ ظ…غŒâ€Œط´ظˆظ†ط¯.")

        return jsonify({
            "ok": True,
            "rows": rows_list,
            "summary": {
                "avg_score": avg_score,
                "class_avg_score": class_avg_score,
                "total_positive": round(total_pos, 2),
                "total_negative": round(total_neg, 2),
                "final_score": final_score,
            },
            "analysis": {
                "level_label": level_label,
                "headline": headline,
                "discipline_note": discipline_note,
                "strengths_text": strengths_text,
                "weaknesses_text": weaknesses_text,
                "recommendations": recommendations,
            },
        })
    finally:
        pass


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", "5050"))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
