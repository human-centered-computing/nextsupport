[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextSupport

## 在线支持

NextSupport 是 NextLife 现有的支持模块，由 **Java 25 LTS / Spring Boot 4.2** 和 **Angular 22 / NextDesign** 实现。它使用共享 NextID 认证和 NextAI 现有的 `support-ai` 代理。服务不含工单数据库、Python 运行时或通知工作进程。

打开 `/nextsupport?help=new`。公共页脚中的链接会传递 `module=<id>`，自动选择当前模块。目录涵盖现有的 49 个模块，并按所在机构及模块权限筛选。回答采用已批准、版本化的指南，列出来源，并明确说明缺少的证据。无法生成回复时仍可阅读指南。

对 `support-ai` 的请求最低按 CONFIDENTIAL 处理，防止本地 Qwen 路径未经说明而回退到外部供应商。对话不创建工单，也不为报告或训练而保存。

## 构建和运行

```sh
# Java 25
mvn -B -f java-support/pom.xml verify
docker build -t hcc/nextsupport:local .
```

设置 `NEXTSUPPORT_ISSUER_URI`、`NEXTSUPPORT_JWKS_URI`、`NEXTSUPPORT_INSTITUTION_ID`、`NEXTSUPPORT_AUDIENCE`（默认为 `nextsupport-api`）和 `NEXTSUPPORT_NEXTAI_URL`。API 监听 8197 端口。机构设置与私有凭据由 NextConfig 管理。

- `GET /api/nextsupport/health`: 独立于推理的 Java 服务健康状态。
- `GET /api/nextsupport/dashboard`: 获授权模块及指南的数量，无工单指标。
- `GET /api/nextsupport/online/modules`: 获授权的模块。
- `GET /api/nextsupport/online/{module}/guides`: 获批准的指南片段。
- `POST /api/nextsupport/online/{module}/answer`: 有证据支持的帮助。

## 已停用的工单系统

所有者批准停用原工单系统及其记录。已删除 Python API、工作进程和 PostgreSQL 部署依赖。通过授权后，原有的工单、类别、服务和队列端点均返回 **410 Gone**，并指引使用在线支持。Java 服务不迁移或保存工单。已存在的离线备份保留在运行部署之外。

[哈兰配置](https://github.com/human-centered-computing/nextconfig/tree/main/harran.edu.tr/NextSupport) · [仅 Java 运行](docs/JAVA-ONLY.md) · [迁移历史](docs/JAVA-ONLINE-SUPPORT-PILOT.md)
