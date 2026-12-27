# HICC 2026 동계방학 프로젝트 대회 BE 개인과제

뉴스 기사를 관리하는 REST API 서버입니다. (Python + FastAPI + SQLite)

## 기술 스택
- Language: Python 3
- Framework: FastAPI
- Database: SQLite (`articles.db`, 서버 재시작 후 데이터 유지)

## 실행 방법

### 1. 패키지 설치
```bash
pip install fastapi uvicorn pydantic requests