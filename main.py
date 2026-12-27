import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from enum import Enum
from typing import List

from fastapi import FastAPI, HTTPException, Path, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

DB_PATH = "articles.db"

app = FastAPI(title="HICC News Articles API — BE 개인과제", version="1.0.0")


# ---------------------------------------------------------
# 1. 데이터베이스(SQLite) 초기화 및 연결 설정
# ---------------------------------------------------------
@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 컬럼명으로 접근 가능하게 설정
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                createdAt TEXT NOT NULL,
                updatedAt TEXT NOT NULL
            )
            """
        )


init_db()


def now_iso() -> str:
    # ISO 8601 형식의 현재 UTC 시각 반환 (예: 2026-12-27T11:00:00Z)
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


# ---------------------------------------------------------
# 2. 데이터 스키마(Pydantic) 및 유효성 검증
# ---------------------------------------------------------
class CategoryEnum(str, Enum):
    TECH = "TECH"
    SOCIETY = "SOCIETY"
    CULTURE = "CULTURE"


class ArticleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")  # additionalProperties: false 대응

    title: str = Field(..., min_length=1, max_length=100)
    content: str = Field(..., min_length=1, max_length=5000)
    author: str = Field(..., min_length=1, max_length=30)
    category: CategoryEnum

    @field_validator("title", "content", "author")
    @classmethod
    def check_not_blank(cls, v: str, info) -> str:
        if not v.strip():
            raise ValueError(f"{info.field_name}은(는) 공백만 입력할 수 없습니다.")
        return v


class Article(BaseModel):
    id: int
    title: str
    content: str
    author: str
    category: CategoryEnum
    createdAt: str
    updatedAt: str


class ArticleList(BaseModel):
    articles: List[Article]
    total: int


# ---------------------------------------------------------
# 3. 예외 처리 핸들러 (명세서에 맞는 400 / 404 JSON 반환)
# ---------------------------------------------------------
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    first_error = exc.errors()[0] if exc.errors() else {}
    msg = first_error.get("msg", "요청 값이 유효하지 않습니다.")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "VALIDATION_ERROR",
            "message": msg,
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    if exc.status_code == status.HTTP_404_NOT_FOUND:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error": "ARTICLE_NOT_FOUND",
                "message": "해당 기사를 찾을 수 없습니다.",
            },
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "HTTP_ERROR",
            "message": str(exc.detail),
        },
    )


# ---------------------------------------------------------
# 4. REST API 엔드포인트 구현 (CRUD 5종)
# ---------------------------------------------------------
@app.get("/api/articles", response_model=ArticleList)
def list_articles():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM articles ORDER BY id DESC"
        ).fetchall()
    articles = [dict(row) for row in rows]
    return {"articles": articles, "total": len(articles)}


@app.post(
    "/api/articles",
    response_model=Article,
    status_code=status.HTTP_201_CREATED,
)
def create_article(payload: ArticleInput):
    now = now_iso()
    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO articles (title, content, author, category, createdAt, updatedAt)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.title,
                payload.content,
                payload.author,
                payload.category.value,
                now,
                now,
            ),
        )
        new_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM articles WHERE id = ?", (new_id,)
        ).fetchone()
    return dict(row)


@app.get("/api/articles/{id}", response_model=Article)
def get_article(id: int = Path(..., ge=1)):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM articles WHERE id = ?", (id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return dict(row)


@app.put("/api/articles/{id}", response_model=Article)
def update_article(payload: ArticleInput, id: int = Path(..., ge=1)):
    now = now_iso()
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM articles WHERE id = ?", (id,)
        ).fetchone()
        if existing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

        conn.execute(
            """
            UPDATE articles
            SET title = ?, content = ?, author = ?, category = ?, updatedAt = ?
            WHERE id = ?
            """,
            (
                payload.title,
                payload.content,
                payload.author,
                payload.category.value,
                now,
                id,
            ),
        )
        updated = conn.execute(
            "SELECT * FROM articles WHERE id = ?", (id,)
        ).fetchone()
    return dict(updated)


@app.delete("/api/articles/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_article(id: int = Path(..., ge=1)):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM articles WHERE id = ?", (id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return Response(status_code=status.HTTP_204_NO_CONTENT)