# HICC 2026 동계방학 프로젝트 대회 BE 개인과제

뉴스 기사를 관리하는 REST API 서버입니다. (Python + FastAPI + SQLite)

## 기술 스택
- Language: Python 3
- Framework: FastAPI
- Database: SQLite (`articles.db`, 서버 재시작 후 데이터 유지)

## 실행 방법

### 1. 패키지 설치
    pip install fastapi uvicorn pydantic requests

### 2. 서버 실행
    uvicorn main:app --host 0.0.0.0 --port 8080 --reload

서버 실행 후 `http://localhost:8080/docs` 에서 Swagger UI로 API 문서를 확인하고 직접 테스트할 수 있습니다.

### 3. API 자동 검증 테스트
서버가 켜진 상태에서 새 터미널을 열고 아래 명령어를 실행합니다.

    python test_api.py

## 테스트 결과
- `test_api.py` 간이 자동 검증 21개 조건 **전체 통과**
  `[통과] 간이 자동 검증 21개 조건. 서버 재시작 후 데이터 유지 여부는 별도로 확인하세요.`
