#!/usr/bin/env python3
"""개인 페이지를 암호화해서 trips/<id>.enc.json 으로 저장 (레포 주인 전용 도구).

앱 로그인 화면에서 아이디 <id> + 비밀번호를 넣으면 브라우저가 이 파일을 받아
복호화해서 페이지를 연다. 레포(공개)에는 암호문만 올라간다.

    python3 scripts/encrypt_page.py <원본.html> <id> <비밀번호>

주의: 원본 html 은 절대 레포에 커밋하지 말 것.
형식: AES-256-GCM, 키는 PBKDF2-SHA256(비밀번호, salt, ITER) — app.js 의 openTrip 과 짝.
"""
import base64
import json
import os
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITER = 250_000
ROOT = Path(__file__).resolve().parent.parent

def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    src, tid, pw = Path(sys.argv[1]), sys.argv[2].lower(), sys.argv[3]
    if not re.fullmatch(r"[a-z][a-z0-9_-]{1,19}", tid):
        sys.exit("id 형식 오류 (앱 로그인 아이디 규칙과 동일)")
    if (ROOT / "data" / "users" / tid).exists():
        sys.exit(f"'{tid}'는 이미 스크립트 사용자 아이디라 쓸 수 없음")
    html = src.read_bytes()
    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
    ct = AESGCM(key).encrypt(iv, html, None)
    b = lambda x: base64.b64encode(x).decode()
    out = ROOT / "trips" / f"{tid}.enc.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"v": 1, "kdf": "PBKDF2-SHA256", "iter": ITER, "salt": b(salt), "iv": b(iv), "ct": b(ct)}) + "\n")
    print(f"{out.relative_to(ROOT)}: {len(html):,} bytes → {out.stat().st_size:,} bytes (암호화)")

if __name__ == "__main__":
    main()
