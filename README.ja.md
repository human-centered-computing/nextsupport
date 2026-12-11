[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextSupport

## オンラインサポート

NextSupport は既存の NextLife サポートモジュールで、**Java 25 LTS / Spring Boot 4.2** と **Angular 22 / NextDesign** で実装されている。共有 NextID 認証と NextAI の既存 `support-ai` エージェントを利用する。チケット用データベース、Python 実行環境、通知ワーカーはない。

`/nextsupport?help=new` を開く。共通フッターのリンクは `module=<id>` を渡し、現在のモジュールを自動で選択する。カタログには現在の49モジュールが含まれ、利用者の所属機関とモジュール権限で絞り込む。回答は承認・版管理済みのガイドに基づき出典を示す。根拠の不足は明示する。生成が利用できなくてもガイドは読める。

`support-ai` への要求では最低分類を CONFIDENTIAL とし、ローカルの Qwen 経路が外部プロバイダーに無断で切り替わらないようにする。会話はチケットを作らず、報告や学習用に保存しない。

## ビルドと実行

```sh
# Java 25
mvn -B -f java-support/pom.xml verify
docker build -t hcc/nextsupport:local .
```

`NEXTSUPPORT_ISSUER_URI`、`NEXTSUPPORT_JWKS_URI`、`NEXTSUPPORT_INSTITUTION_ID`、`NEXTSUPPORT_AUDIENCE`（既定は `nextsupport-api`）、`NEXTSUPPORT_NEXTAI_URL` を設定する。API はポート8197で待ち受ける。機関の設定と非公開の認証情報は NextConfig で管理する。

- `GET /api/nextsupport/health`: 推論と独立した Java サービスの稼働状態。
- `GET /api/nextsupport/dashboard`: 許可済みのモジュールとガイドの件数。チケットの指標はない。
- `GET /api/nextsupport/online/modules`: アクセスが許可されたモジュール。
- `GET /api/nextsupport/online/{module}/guides`: 承認済みガイドの抜粋。
- `POST /api/nextsupport/online/{module}/answer`: 根拠に基づいたサポート。

## 廃止されたチケットシステム

所有者は旧チケットシステムとその記録の廃止を承認した。Python の API、ワーカー、PostgreSQL のデプロイ依存関係は削除された。旧チケット・カテゴリ・サービス・キューのエンドポイントは認証後に **410 Gone** を返し、オンラインサポートへ案内する。Java サービスにはチケットの移行もストアもない。既存のオフラインバックアップは稼働中のデプロイ外に残る。

[ハランの設定](https://github.com/human-centered-computing/nextconfig/tree/main/harran.edu.tr/NextSupport) · [Java のみの運用](docs/JAVA-ONLY.md) · [移行の履歴](docs/JAVA-ONLINE-SUPPORT-PILOT.md)
