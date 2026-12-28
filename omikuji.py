import random
from flask import Flask, render_template_string, redirect, url_for, session

app = Flask(__name__)
# セッションを使うための秘密鍵（任意の文字列に変更してOK）
app.secret_key = "omikuji-secret-key"

# ==========================================
# 設定エリア
# ==========================================
# 通常の演出動画（staticフォルダ内に配置、またはURL）
DEFAULT_VIDEO = "ensyutu.mov"

# weight       : 出やすさ（合計100で「%」）
# image        : 結果画像（Noneなら文字のみ）
# special_video: 特殊演出の動画ファイル名またはURL（不要なら省略またはNone）
# special_prob : 特殊演出が発生する確率（0.0 〜 1.0。70%なら 0.7）
OMIKUJI_LIST = [
    {"name": "超吉",   "weight": 10,  "image": "tyoukiti.png", "special_video": "putyun.mov", "special_prob": 0.6},
    {"name": "大大吉", "weight": 10,  "image": "daidaikiti.png", "special_video": "gekiatu.mov", "special_prob": 0.6},
    {"name": "大吉",   "weight": 10, "image": "daikiti.png"},
    {"name": "中吉",   "weight": 10, "image": "tyuukiti.png"},
    {"name": "吉",     "weight": 10, "image": "kiti.png"},
    {"name": "小吉",   "weight": 10, "image": "syoukiti.png"},
    {"name": "凶",     "weight": 10, "image": "kyou.png"},
    {"name": "大凶",   "weight": 10,  "image": "daikyou.png"},
    {"name": "大大凶", "weight": 10,  "image": "daidaikyou.png"},
    {"name": "超凶",   "weight": 10,  "image": "tyoukyou.png"},
]

# ==========================================
# HTMLテンプレート
# ==========================================
INDEX_HTML = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>おみくじ</title>
    <style>
        body {
            margin: 0;
            height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            font-family: sans-serif;
            background-color: #ffffff;
        }
        a {
            font-size: 2rem;
            color: #000000;
            text-decoration: none;
        }
        a:hover {
            opacity: 0.6;
        }
    </style>
</head>
<body>
    <a href="/draw">おみくじを引く</a>
</body>
</html>
"""

MOVIE_HTML = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>抽選中...</title>
    <style>
        body {
            margin: 0;
            height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            background-color: #ffffff;
            overflow: hidden;
        }
        video {
            width: 100vw;
            height: 100vh;
            object-fit: contain;
        }
        .skip-link {
            position: fixed;
            bottom: 20px;
            right: 24px;
            color: rgba(255, 255, 255, 0.7);
            text-decoration: none;
            font-family: sans-serif;
            font-size: 0.9rem;
        }
        .skip-link:hover {
            color: #ffffff;
        }
    </style>
</head>
<body>
    <video id="effectVideo" src="{{ video_url }}" autoplay muted playsinline></video>
    <a href="/result" class="skip-link">スキップ</a>

    <script>
        const video = document.getElementById("effectVideo");

        video.addEventListener("ended", () => {
            window.location.href = "/result";
        });

        video.addEventListener("error", () => {
            window.location.href = "/result";
        });
    </script>
</body>
</html>
"""

RESULT_HTML = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>結果：{{ name }}</title>
    <style>
        body {
            margin: 0;
            height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            font-family: sans-serif;
            background-color: #ffffff;
        }
        .result-text {
            font-size: 5rem;
            font-weight: bold;
            color: #000000;
        }
        .result-image {
            max-width: 90vw;
            max-height: 80vh;
            object-fit: contain;
        }
        .back-link {
            margin-top: 2rem;
            font-size: 1rem;
            color: #666666;
            text-decoration: none;
        }
        .back-link:hover {
            text-decoration: underline;
        }
    </style>
</head>
<body>
    {% if image_url %}
        <img src="{{ image_url }}" alt="{{ name }}" class="result-image">
    {% else %}
        <div class="result-text">{{ name }}</div>
    {% endif %}
    <a href="/" class="back-link">トップへ戻る</a>
</body>
</html>
"""

# ==========================================
# ヘルパー関数
# ==========================================
def resolve_media_url(path):
    if not path:
        return None
    if path.startswith(("http://", "https://")):
        return path
    return f"/static/{path}"

# ==========================================
# ルーティング・抽選処理
# ==========================================
@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

@app.route("/draw")
def draw():
    # 1. おみくじを抽選
    weights = [item["weight"] for item in OMIKUJI_LIST]
    result = random.choices(OMIKUJI_LIST, weights=weights, k=1)[0]

    # 2. 再生する動画を決定（特殊演出の抽選）
    video_file = DEFAULT_VIDEO
    special_video = result.get("special_video")
    special_prob = result.get("special_prob", 0.0)

    if special_video and random.random() < special_prob:
        video_file = special_video

    # 3. 結果と動画URLをセッションに保存
    session["result_name"] = result["name"]
    session["result_image"] = resolve_media_url(result["image"])
    session["video_url"] = resolve_media_url(video_file)

    if session["video_url"]:
        return redirect(url_for("movie"))
    return redirect(url_for("result"))

@app.route("/movie")
def movie():
    video_url = session.get("video_url")
    if not video_url:
        return redirect(url_for("result"))
    return render_template_string(MOVIE_HTML, video_url=video_url)

@app.route("/result")
def result():
    name = session.get("result_name")
    if not name:
        return redirect(url_for("index"))
    image_url = session.get("result_image")
    return render_template_string(RESULT_HTML, name=name, image_url=image_url)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)