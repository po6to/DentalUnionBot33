import time

# عدد الثواني بين كل رسالتين
COOLDOWN = 10

# آخر وقت إرسال لكل مستخدم
_last_messages = {}


def can_send(user_id: int):
    now = time.time()

    if user_id not in _last_messages:
        _last_messages[user_id] = now
        return True, 0

    passed = now - _last_messages[user_id]

    if passed >= COOLDOWN:
        _last_messages[user_id] = now
        return True, 0

    remaining = int(COOLDOWN - passed) + 1
    return False, remaining