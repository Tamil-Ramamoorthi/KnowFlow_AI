from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_name: str = "KnowFlow AI API"
    environment: str = Field(default="development", alias="API_ENVIRONMENT")
    supabase_url: str = Field(default="", alias="SUPABASE_URL")
    supabase_anon_key: str = Field(default="", alias="SUPABASE_ANON_KEY")
    supabase_jwt_issuer: str = Field(default="", alias="SUPABASE_JWT_ISSUER")
    supabase_jwks_url: str = Field(default="", alias="SUPABASE_JWKS_URL")
    supabase_jwt_audience: str = Field(default="authenticated", alias="SUPABASE_JWT_AUDIENCE")
    api_cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"], alias="API_CORS_ORIGINS")
    request_timeout_seconds: float = Field(default=10.0, alias="API_REQUEST_TIMEOUT_SECONDS", gt=0, le=60)
    document_max_bytes: int = Field(default=25 * 1024 * 1024, alias="DOCUMENT_MAX_BYTES", gt=0)
    document_max_pages: int = Field(default=200, alias="DOCUMENT_MAX_PAGES", gt=0)
    rag_chunk_target_tokens: int = Field(default=450, alias="RAG_CHUNK_TARGET_TOKENS", gt=0)
    rag_chunk_overlap_tokens: int = Field(default=75, alias="RAG_CHUNK_OVERLAP_TOKENS", ge=0)
    rag_chunk_min_tokens: int = Field(default=80, alias="RAG_CHUNK_MIN_TOKENS", gt=0)
    rag_chunk_max_tokens: int = Field(default=900, alias="RAG_CHUNK_MAX_TOKENS", gt=0)
    ollama_base_url: str = Field(default="http://127.0.0.1:11434", alias="OLLAMA_BASE_URL")
    ollama_timeout_seconds: float = Field(default=60.0, alias="OLLAMA_TIMEOUT_SECONDS", gt=0, le=600)
    embedding_model: str = Field(default="nomic-embed-text:latest", alias="EMBEDDING_MODEL", min_length=1, max_length=120)
    embedding_dimension: int = Field(default=768, alias="EMBEDDING_DIMENSION", gt=0)
    embedding_batch_size: int = Field(default=32, alias="EMBEDDING_BATCH_SIZE", gt=0, le=256)
    embedding_max_retries: int = Field(default=3, alias="EMBEDDING_MAX_RETRIES", ge=0, le=10)
    embedding_retry_base_seconds: float = Field(default=0.5, alias="EMBEDDING_RETRY_BASE_SECONDS", ge=0, le=30)
    chroma_mode: str = Field(default="remote", alias="CHROMA_MODE", pattern=r"^(remote|local)$")
    chroma_server_host: str = Field(default="localhost", alias="CHROMA_SERVER_HOST", min_length=1, max_length=253)
    chroma_server_port: int = Field(default=8001, alias="CHROMA_SERVER_PORT", ge=1, le=65535)
    chroma_server_ssl: bool = Field(default=False, alias="CHROMA_SERVER_SSL")
    chroma_persist_directory: str = Field(default=".chroma", alias="CHROMA_PERSIST_DIRECTORY", min_length=1)
    chroma_collection_name: str = Field(default="knowflow_chunks", alias="CHROMA_COLLECTION_NAME", min_length=1, max_length=40)
    retrieval_default_top_k: int = Field(default=40, alias="RAG_DENSE_TOP_K", gt=0, le=200)
    retrieval_similarity_threshold: float = Field(default=0.35, alias="RAG_SIMILARITY_THRESHOLD", ge=0, le=1)
    retrieval_max_results: int = Field(default=10, alias="RAG_MAX_RETRIEVAL_RESULTS", gt=0, le=50)
    retrieval_max_context_tokens: int = Field(default=6000, alias="RAG_MAX_CONTEXT_TOKENS", gt=0, le=32000)
    retrieval_max_query_chars: int = Field(default=10000, alias="RAG_MAX_QUERY_CHARS", gt=0, le=50000)
    llm_model: str = Field(default="llama3.2:latest", alias="LLM_MODEL", min_length=1, max_length=120)
    llm_temperature: float = Field(default=0.2, alias="LLM_TEMPERATURE", ge=0, le=2)
    llm_max_output_tokens: int = Field(default=800, alias="LLM_MAX_OUTPUT_TOKENS", gt=0, le=8192)
    llm_timeout_seconds: float = Field(default=120.0, alias="LLM_TIMEOUT_SECONDS", gt=0, le=600)
    llm_prompt_version: str = Field(default="phase06-v1", alias="LLM_PROMPT_VERSION", min_length=1, max_length=40)
    verification_model: str = Field(default="llama3.2:latest", alias="VERIFICATION_MODEL", min_length=1, max_length=120)
    verification_temperature: float = Field(default=0.0, alias="VERIFICATION_TEMPERATURE", ge=0, le=2)
    verification_max_output_tokens: int = Field(default=1200, alias="VERIFICATION_MAX_OUTPUT_TOKENS", gt=0, le=8192)
    verification_prompt_version: str = Field(default="phase07-v1", alias="VERIFICATION_PROMPT_VERSION", min_length=1, max_length=40)

    @staticmethod
    def _is_placeholder(value: str) -> bool:
        normalized = value.strip().lower()
        return not normalized or normalized.startswith("your") or "placeholder" in normalized or normalized in {"changeme", "example"}

    @property
    def supabase_configuration_ready(self) -> bool:
        required = (self.supabase_url, self.supabase_anon_key, self.supabase_jwt_issuer, self.supabase_jwks_url)
        return all(not self._is_placeholder(value) for value in required)

    @field_validator("api_cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def validate_document_processing_limits(self) -> "Settings":
        if self.rag_chunk_target_tokens > self.rag_chunk_max_tokens:
            raise ValueError("RAG_CHUNK_TARGET_TOKENS cannot exceed RAG_CHUNK_MAX_TOKENS")
        if self.rag_chunk_overlap_tokens >= self.rag_chunk_target_tokens:
            raise ValueError("RAG_CHUNK_OVERLAP_TOKENS must be smaller than RAG_CHUNK_TARGET_TOKENS")
        if self.rag_chunk_min_tokens > self.rag_chunk_max_tokens:
            raise ValueError("RAG_CHUNK_MIN_TOKENS cannot exceed RAG_CHUNK_MAX_TOKENS")
        if "llama" in self.embedding_model.lower():
            raise ValueError("EMBEDDING_MODEL must be an embedding model, not a llama model")
        if self.llm_model.strip().lower() == self.embedding_model.strip().lower():
            raise ValueError("LLM_MODEL must be separate from EMBEDDING_MODEL")
        if self.verification_model.strip().lower() == self.embedding_model.strip().lower():
            raise ValueError("VERIFICATION_MODEL must be separate from EMBEDDING_MODEL")
        return self

    def model_post_init(self, __context: object) -> None:
        if self.supabase_url:
            base = self.supabase_url.rstrip("/")
            if not self.supabase_jwt_issuer:
                self.supabase_jwt_issuer = f"{base}/auth/v1"
            if not self.supabase_jwks_url:
                self.supabase_jwks_url = f"{base}/auth/v1/.well-known/jwks.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
