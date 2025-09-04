# 🍎 PickPoint API Guide for iOS Development

## 📋 Overview
PickPoint는 위치 기반 체크인과 룰렛 시스템을 제공하는 백엔드 API입니다.

**Base URL**: `http://localhost:8000` (개발용)
**API Version**: `/v1`

## 🔐 Authentication

모든 API는 JWT Bearer 토큰 인증이 필요합니다 (인증 API 제외).

```
Authorization: Bearer {access_token}
```

### POST `/v1/auth/signup` - 회원가입
```json
// Request
{
  "email": "user@example.com",
  "password": "password123",
  "full_name": "홍길동"
}

// Response (201)
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "full_name": "홍길동",
    "is_active": true,
    "created_at": "2025-09-04T12:00:00"
  }
}
```

### POST `/v1/auth/login` - 로그인
```json
// Request (Form Data)
{
  "username": "user@example.com",  // 이메일 사용
  "password": "password123"
}

// Response (200)
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

## 📍 통합 스케줄 API (권장)

### POST `/v1/schedules` - 스케줄 등록 (주소 + 시간)
**프론트엔드에서 가장 자주 사용할 API**

```json
// Request
{
  "place_name": "우리집",
  "place_description": "집",
  "address": "서울특별시 중구 명동길 26",
  "scheduled_date": "2025-09-05",
  "arrival_time": "14:30",
  "timezone": "Asia/Seoul"
}

// Response (201)
{
  "schedule_id": "uuid",
  "user_place_id": "uuid", 
  "place_id": "uuid",
  "place_name": "우리집",
  "place_description": "집",
  "address": "서울특별시 중구 명동길 26",
  "latitude": 37.5665,
  "longitude": 126.9780,
  "scheduled_date": "2025-09-05",
  "arrival_time": "14:30",
  "timezone": "Asia/Seoul",
  "created_at": "2025-09-04T12:00:00"
}
```

### GET `/v1/schedules` - 사용자 스케줄 목록
```json
// Response (200)
[
  {
    "schedule_id": "uuid",
    "user_place_id": "uuid",
    "place_id": "uuid", 
    "place_name": "우리집",
    "place_description": "집",
    "address": "서울특별시 중구 명동길 26",
    "latitude": 37.5665,
    "longitude": 126.9780,
    "scheduled_date": "2025-09-05",
    "arrival_time": "14:30",
    "timezone": "Asia/Seoul",
    "created_at": "2025-09-04T12:00:00"
  }
]
```

## 📲 체크인 API

### GET `/v1/checkins/eligibility` - 체크인 가능 여부 확인
```
Query Parameters:
- placeId: string (UUID)
- lat: number (위도)
- lng: number (경도)
```

```json
// Response (200)
{
  "eligible": true,
  "reason": "ELIGIBLE",
  "distance_meters": 15.5,
  "next_eligible_time": null,
  "expected_spin_rewards": 2
}

// 가능한 reason 값:
// - "ELIGIBLE": 체크인 가능
// - "LOCATION_TOO_FAR": 거리 초과 (500m 반경 밖)
// - "TIME_WINDOW_CLOSED": 시간 윈도우 밖 (30분 전~후)
// - "ALREADY_CHECKED_IN": 오늘 이미 체크인함
```

### POST `/v1/checkins` - 체크인 실행
**중요: Idempotency-Key 헤더 필수**

```json
// Headers
{
  "Authorization": "Bearer {token}",
  "Idempotency-Key": "checkin-unique-key-123"
}

// Request
{
  "place_id": "uuid",
  "latitude": 37.5665,
  "longitude": 126.9780
}

// Response (201) - 신규 체크인
{
  "id": "uuid",
  "user_id": "uuid",
  "place_id": "uuid", 
  "latitude": 37.5665,
  "longitude": 126.9780,
  "distance_meters": 15.5,
  "created_at": "2025-09-04T12:00:00",
  "spin_rewards": 2,
  "already_completed": false
}

// Response (201) - 중복 체크인
{
  "id": "uuid",
  "user_id": "uuid",
  "place_id": "uuid",
  "latitude": 37.5665, 
  "longitude": 126.9780,
  "distance_meters": 15.5,
  "created_at": "2025-09-04T09:00:00", // 기존 체크인 시간
  "spin_rewards": 0, // 중복이므로 0
  "already_completed": true // 중복 체크인 플래그
}
```

## 🎰 룰렛 시스템

### GET `/v1/spins/balance` - 스핀 잔액 조회
```json
// Response (200)
{
  "user_id": "uuid",
  "balance": 5
}
```

### POST `/v1/roulette/spin` - 룰렛 실행
**중요: Idempotency-Key 헤더 필수**

```json
// Headers
{
  "Authorization": "Bearer {token}",
  "Idempotency-Key": "spin-unique-key-456"
}

// Request Body: {} (빈 객체)

// Response (201)
{
  "id": "uuid",
  "user_id": "uuid",
  "result": "축하합니다! 커피 쿠폰에 당첨되었습니다!",
  "spins_consumed": 1,
  "created_at": "2025-09-04T12:00:00"
}
```

### GET `/v1/spins/ledger` - 스핀 내역 조회
```json
// Response (200)
[
  {
    "id": "uuid",
    "user_id": "uuid", 
    "amount": 2,
    "transaction_type": "EARNED",
    "reason": "서울특별시 중구 명동길 26 체크인 (정시 도착 보너스)",
    "created_at": "2025-09-04T12:00:00"
  },
  {
    "id": "uuid", 
    "user_id": "uuid",
    "amount": -1,
    "transaction_type": "CONSUMED", 
    "reason": "룰렛 실행",
    "created_at": "2025-09-04T12:05:00"
  }
]
```

## ⚡️ 핵심 비즈니스 로직

### 체크인 제한 규칙
- **거리 제한**: 500m 반경 내에서만 가능
- **시간 제한**: 도착 예정시간 ±30분 (총 60분)
- **중복 제한**: 같은 장소는 하루 1회만 가능
  - 다른 장소는 각각 1회씩 가능
  - 같은 장소 여러 시간대 등록해도 하루 1회만

### 룰렛 기회 지급
- **정시 도착** (예정시간 이전): 2회
- **지각 도착** (예정시간 이후): 1회  
- **중복 체크인**: 0회

### 멱등성 (Idempotency)
체크인과 룰렛 API는 `Idempotency-Key` 헤더 필수:
```
Idempotency-Key: checkin-20250904-place123
```

## 🛠 iOS 개발 시 주의사항

### 1. 위치 권한
- `CoreLocation` 사용해서 정확한 위도/경도 필요
- 체크인 전에 항상 eligibility 확인 권장

### 2. 에러 처리
```json
// 공통 에러 형식
{
  "detail": {
    "error": {
      "code": "ERROR_CODE",
      "message": "사용자용 메시지"
    }
  }
}
```

### 3. 토큰 관리
- Access token 만료 시 refresh token으로 갱신
- 만료: 8일 (access), 30일 (refresh)

### 4. 시간 처리
- 모든 시간은 ISO 8601 형식
- 서버는 한국 시간(Asia/Seoul) 기준
- `arrival_time`은 "HH:MM" 형식 (24시간제)

### 5. UUID 처리
- 모든 ID는 UUID 형식
- iOS의 `UUID` 타입 사용 권장

## 🧪 테스트 계정

```
이메일: demo@pickpoint.app  
비밀번호: demo1234
초기 스핀: 5개
```

## 🔗 API 문서

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📱 iOS 구현 체크리스트

- [ ] JWT 토큰 저장/관리 (Keychain)
- [ ] 위치 권한 요청 및 처리
- [ ] 네트워크 에러 처리 및 재시도
- [ ] 오프라인 상태 처리
- [ ] 멱등성 키 생성 로직
- [ ] 체크인 성공/실패 피드백 UI
- [ ] 룰렛 애니메이션 및 결과 표시
- [ ] 스핀 잔액 표시
- [ ] 스케줄 목록 및 관리 UI

---

**개발 시 질문이나 이슈가 있으면 백엔드 개발자에게 문의해주세요!** 🚀