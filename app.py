import requests
from flask import Flask, render_template, request, redirect, url_for ### redirect, url_forを追加
from flask_sqlalchemy import SQLAlchemy ### 追加
from config import TMDB_API_KEY

app = Flask(__name__)

### --- ここからデータベース設定を追加 ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///favorites.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

### --- お気に入り映画のモデルを定義 ---
class FavoriteMovie(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tmdb_id = db.Column(db.Integer, unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    poster_path = db.Column(db.String(200), nullable=False)

    def __repr__(self):
        return f'<FavoriteMovie {self.title}>'

# TMDB APIの基本URLとエンドポイント
TMDB_BASE_URL = 'https://api.themoviedb.org/3'
SEARCH_ENDPOINT = '/search/movie'

@app.route('/', methods=['GET']) # GETメソッドのみ受け付けるように変更
def index():
    movies = []
    # GETリクエストのURLパラメータから値を取得
    query = request.args.get('query', '')
    page = request.args.get('page', 1, type=int)

    # テンプレートに渡すための変数を初期化
    total_pages = 0
    
    if query:
        # APIリクエストのためのパラメータを準備
        params = {
            'api_key': TMDB_API_KEY,
            'query': query,
            'language': 'ja-JP',
            'page': page # ページ番号を追加
        }
        
        # TMDB APIにリクエストを送信
        full_url = f"{TMDB_BASE_URL}{SEARCH_ENDPOINT}"
        response = requests.get(full_url, params=params)
        
        # レスポンスが成功した場合、JSONから映画データを取得
        if response.status_code == 200:
            data = response.json()
            movies = data.get('results', [])
            total_pages = data.get('total_pages', 0)

    return render_template('index.html', movies=movies, query=query, current_page=page, total_pages=total_pages)


# 映画詳細ページのルート
@app.route('/movie/<int:movie_id>')
def movie_details(movie_id):
    # 映画詳細情報を取得するためのAPIエンドポイント
    details_endpoint = f'/movie/{movie_id}'
    
    # APIリクエストのためのパラメータ
    params = {
        'api_key': TMDB_API_KEY,
        'language': 'ja-JP'
    }
    
    # TMDB APIにリクエストを送信
    full_url = f"{TMDB_BASE_URL}{details_endpoint}"
    response = requests.get(full_url, params=params)
    
    movie_data = {}
    if response.status_code == 200:
        movie_data = response.json()

    return render_template('details.html', movie=movie_data)



# お気に入りに追加するルート
@app.route('/add_favorite', methods=['POST'])
def add_favorite():
    # フォームから送られてきた映画情報を取得
    tmdb_id = request.form.get('tmdb_id')
    title = request.form.get('title')
    poster_path = request.form.get('poster_path')
    
    # すでにお気に入りに登録済みかチェック
    existing_favorite = FavoriteMovie.query.filter_by(tmdb_id=tmdb_id).first()
    
    # 未登録の場合のみデータベースに追加
    if not existing_favorite:
        new_favorite = FavoriteMovie(
            tmdb_id=int(tmdb_id),
            title=title,
            poster_path=poster_path
        )
        db.session.add(new_favorite)
        db.session.commit()
        
    return redirect(url_for('movie_details', movie_id=tmdb_id))

# お気に入り一覧ページ
@app.route('/favorites')
def favorites():
    all_favorites = FavoriteMovie.query.all()
    return render_template('favorites.html', movies=all_favorites)

# お気に入りから削除するルート
@app.route('/remove_favorite/<int:favorite_id>', methods=['POST'])
def remove_favorite(favorite_id):
    favorite_to_remove = FavoriteMovie.query.get_or_404(favorite_id)
    db.session.delete(favorite_to_remove)
    db.session.commit()
    return redirect(url_for('favorites'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()    
    app.run(debug=True)