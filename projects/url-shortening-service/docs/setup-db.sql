-- URL Shortening Service 用のデータベースを作る（最初に1回だけ。人間が実行する）
-- 本編の MySQL コンテナ（compose.yaml の db）に、本編の blog とは別のデータベースを足す
--
-- 実行（リポジトリ直下で）:
--   docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' < projects/url-shortening-service/docs/setup-db.sql

-- アプリが使うデータベース。絵文字も保存できる文字コードにする
CREATE DATABASE IF NOT EXISTS shortener CHARACTER SET utf8mb4;

-- 本編と同じ django ユーザーに、このデータベースだけを触る権限を渡す
GRANT ALL PRIVILEGES ON shortener.* TO 'django'@'%';

-- pytest が一時的に作って消す、テスト用のデータベース（名前は test_ + 元の名前）
GRANT ALL PRIVILEGES ON test_shortener.* TO 'django'@'%';
