# 🎯 PickPoint Server

장소 기반 체크인 및 룰렛 서비스의 FastAPI 백엔드 API

## 🚀 빠른 시작

### Docker Compose 사용 (권장)

```bash
# 1. 환경 설정
cp .env.example .env

# 2. Docker 서비스 실행
docker compose up -d

# 3. 데모 데이터 생성
python scripts/seed_demo.py

# 4. API 문서 확인
open http://localhost:8000/docs
```

### 로컬 개발 환경

```bash
# 1. 의존성 설치
pip install -r requirements.txt

# 2. 환경 설정
cp .env.example .env
# .env 파일의 DATABASE_URL, SECRET_KEY 등 수정

# 3. 데이터베이스 마이그레이션
alembic upgrade head

# 4. 서버 실행
uvicorn app.main:app --reload

# 5. 데모 데이터 생성
python scripts/seed_demo.py
```

## 🎮 API 테스트 방법

### 1. FastAPI Docs 사용
- http://localhost:8000/docs 에서 Swagger UI로 테스트
- Authorization에 Bearer 토큰 입력 후 사용

### 2. HTML 테스터 사용
- `public/test.html` 파일을 Live Server로 열기
- 브라우저에서 직접 API 호출 테스트 가능

### 3. 데모 계정 정보
- 이메일: `demo@pickpoint.app`
- 비밀번호: `demo1234` 
- 초기 스핀: 5개

## 📁 프로젝트 구조

```
server/
├── app/
│   ├── api/                # API 라우터들
│   │   ├── auth.py         # 인증 (회원가입/로그인)
│   │   ├── places.py       # 장소 관리
│   │   ├── schedules.py    # 스케줄 관리  
│   │   ├── checkins.py     # 체크인 처리
│   │   ├── spins.py        # 스핀 내역 관리
│   │   └── roulette.py     # 룰렛 실행
│   ├── core/               # 핵심 설정
│   │   ├── config.py       # 환경 설정
│   │   ├── security.py     # JWT 인증
│   │   └── idempotency.py  # 멱등성 처리
│   ├── models/             # SQLAlchemy 모델들
│   ├── schemas/            # Pydantic 스키마들
│   ├── services/           # 비즈니스 로직
│   │   ├── geo_time.py     # 위치/시간 계산
│   │   └── spins.py        # 스핀 관리 로직
│   └── main.py             # FastAPI 앱
├── migrations/             # Alembic 마이그레이션
├── scripts/
│   └── seed_demo.py        # 데모 데이터 생성
├── public/
│   └── test.html           # API 테스터 HTML
├── tests/
│   └── test_basic.py       # 기본 테스트들
├── docker-compose.yml      # Docker 설정
├── Dockerfile              # 컨테이너 이미지
├── .env.example            # 환경변수 예제
└── README.md
```

## 🔧 핵심 기능

### 1. 사용자 인증
- JWT 기반 액세스/리프레시 토큰
- 회원가입/로그인 API

### 2. 장소 및 스케줄 관리  
- 위도/경도 기반 장소 등록
- 요일별 시간대 스케줄 설정
- 유예시간(grace period) 지원

### 3. 체크인 시스템
- **거리 기반 검증**: 500m 반경 내에서만 체크인 가능 (Haversine 공식 사용)
- **시간 윈도우**: 도착 예정시간 30분 전~후 총 60분간 체크인 가능
- **악용 방지 설계**: 같은 장소는 하루 1회만 체크인 가능
  - ✅ 다른 장소 = 각각 1회씩 체크인 가능 (실제 이동 유도)
  - ❌ 같은 장소 = 시간대 달라도 하루 1회만 (스팸 방지)
- **차등 보상**: 정시 도착 시 룰렛 기회 2회, 지각 시 1회
- **멱등성 보장**: Idempotency-Key로 중복 요청 방지
- **중복 체크인 처리**: 409 에러 대신 201 + `already_completed: true` 응답

### 4. 스핀 시스템
- 체크인 성공 시 스핀 1개 적립
- 스핀 획득/사용 내역 추적
- 잔액 관리

### 5. 룰렛 시스템  
- 스핀 소모하여 룰렛 실행
- MVP 버전 (랜덤 결과)
- 멱등성 보장

## 🛠 개발 명령어

```bash
# 개발 서버 실행
make dev

# 의존성 업데이트
make freeze

# 테스트 실행
pytest tests/

# 데이터베이스 마이그레이션
alembic upgrade head

# 새 마이그레이션 생성
alembic revision --autogenerate -m "description"
```

## 🔒 보안 기능

- **JWT 인증**: 액세스/리프레시 토큰 기반
- **비밀번호 암호화**: bcrypt 해싱
- **CORS 설정**: 개발용 CORS 허용
- **Idempotency**: 중복 요청 방지
- **입력 검증**: Pydantic으로 데이터 검증

## 📊 API 엔드포인트

### 인증
- `POST /v1/auth/signup` - 회원가입
- `POST /v1/auth/login` - 로그인

### 장소
- `GET /v1/places` - 장소 목록 조회
- `POST /v1/places` - 새 장소 등록  
- `GET /v1/places/{placeId}` - 특정 장소 조회

### 스케줄
- `GET /v1/places/{placeId}/schedules` - 장소 스케줄 조회
- `POST /v1/places/{placeId}/schedules` - 새 스케줄 등록

### 체크인
- `GET /v1/checkins/eligibility` - 체크인 가능 여부 확인
- `POST /v1/checkins` - 체크인 수행

### 스핀
- `GET /v1/spins/balance` - 스핀 잔액 조회
- `GET /v1/spins/ledger` - 스핀 내역 조회

### 룰렛
- `POST /v1/roulette/spin` - 룰렛 실행

### 헬스체크
- `GET /health` - 서버 상태 확인

## 🧪 테스트

```bash
# 전체 테스트 실행
pytest

# 특정 테스트 실행
pytest tests/test_basic.py::TestAuth::test_login_success

# 커버리지와 함께 실행
pytest --cov=app tests/
```

## 📝 환경 변수

주요 환경 변수들 (`.env.example` 참조):

- `DATABASE_URL`: PostgreSQL 연결 URL
- `SECRET_KEY`: JWT 서명용 시크릿 키
- `BACKEND_CORS_ORIGINS`: CORS 허용 도메인 목록
- `ACCESS_TOKEN_EXPIRE_MINUTES`: 액세스 토큰 만료 시간
- `DEBUG`: 디버그 모드 활성화

## 🐳 Docker 배포

```bash
# 이미지 빌드
docker build -t pickpoint-api .

# 컨테이너 실행
docker run -p 8000:8000 pickpoint-api

# Docker Compose로 전체 스택 실행
docker compose up -d
```

## 🔍 문제 해결

### 데이터베이스 연결 오류
- PostgreSQL이 실행 중인지 확인
- `.env` 파일의 `DATABASE_URL` 설정 확인

### 마이그레이션 오류  
```bash
# 마이그레이션 초기화
alembic stamp head

# 새 마이그레이션 생성
alembic revision --autogenerate -m "init"
```

### CORS 오류
- `.env` 파일의 `BACKEND_CORS_ORIGINS`에 프론트엔드 URL 추가

## 📚 추가 리소스

- [FastAPI 문서](https://fastapi.tiangolo.com/)
- [SQLAlchemy 문서](https://docs.sqlalchemy.org/)
- [Alembic 문서](https://alembic.sqlalchemy.org/)
- [Pydantic 문서](https://docs.pydantic.dev/)
