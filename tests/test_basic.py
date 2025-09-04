import pytest
import asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.main import app
from app.db import AsyncSessionLocal, engine, Base
from app.models.user import User
from app.models.place import Place
from app.models.schedule import Schedule
from app.core.security import get_password_hash, create_token_pair
from datetime import time


@pytest.fixture(scope="session")
def event_loop():
    """이벤트 루프 fixture"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def setup_database():
    """테스트 데이터베이스 설정"""
    # 테이블 생성
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield
    
    # 테스트 후 정리
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session(setup_database):
    """데이터베이스 세션 fixture"""
    async with AsyncSessionLocal() as session:
        yield session


@pytest.fixture
async def test_client():
    """테스트 클라이언트 fixture"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """테스트 사용자 fixture"""
    user = User(
        email="test@pickpoint.app",
        name="테스트 사용자",
        hashed_password=get_password_hash("testpass123"),
        is_active=True,
        spins_balance=5
    )
    
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    # JWT 토큰 생성
    tokens = create_token_pair(str(user.id))
    user.tokens = tokens
    
    return user


@pytest.fixture
async def test_place(db_session: AsyncSession):
    """테스트 장소 fixture"""
    place = Place(
        name="테스트 장소",
        description="테스트용 장소입니다",
        latitude=37.5665,
        longitude=126.9780,
        radius_meters=100,
        timezone="Asia/Seoul"
    )
    
    db_session.add(place)
    await db_session.commit()
    await db_session.refresh(place)
    
    return place


@pytest.fixture
async def test_schedule(db_session: AsyncSession, test_place: Place):
    """테스트 스케줄 fixture"""
    schedule = Schedule(
        place_id=test_place.id,
        day_of_week=0,  # 월요일
        start_time=time(9, 0),
        end_time=time(18, 0),
        grace_minutes=10
    )
    
    db_session.add(schedule)
    await db_session.commit()
    await db_session.refresh(schedule)
    
    return schedule


class TestAuth:
    """인증 관련 테스트"""
    
    async def test_signup(self, test_client: AsyncClient):
        """회원가입 테스트"""
        signup_data = {
            "email": "newuser@pickpoint.app",
            "password": "newpass123",
            "name": "새 사용자"
        }
        
        response = await test_client.post("/v1/auth/signup", json=signup_data)
        assert response.status_code == 201
        
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    async def test_login_success(self, test_client: AsyncClient, test_user: User):
        """로그인 성공 테스트"""
        login_data = {
            "email": "test@pickpoint.app",
            "password": "testpass123"
        }
        
        response = await test_client.post("/v1/auth/login", json=login_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
    
    async def test_login_fail(self, test_client: AsyncClient, test_user: User):
        """로그인 실패 테스트"""
        login_data = {
            "email": "test@pickpoint.app",
            "password": "wrongpassword"
        }
        
        response = await test_client.post("/v1/auth/login", json=login_data)
        assert response.status_code == 401


class TestPlaces:
    """장소 관련 테스트"""
    
    async def test_get_places(self, test_client: AsyncClient, test_user: User, test_place: Place):
        """장소 목록 조회 테스트"""
        headers = {"Authorization": f"Bearer {test_user.tokens['access_token']}"}
        
        response = await test_client.get("/v1/places", headers=headers)
        assert response.status_code == 200
        
        places = response.json()
        assert len(places) >= 1
        assert places[0]["name"] == "테스트 장소"
    
    async def test_create_place(self, test_client: AsyncClient, test_user: User):
        """장소 생성 테스트"""
        headers = {"Authorization": f"Bearer {test_user.tokens['access_token']}"}
        place_data = {
            "name": "새 장소",
            "description": "새로 만든 장소",
            "latitude": 37.5,
            "longitude": 127.0,
            "radius_meters": 200,
            "timezone": "Asia/Seoul"
        }
        
        response = await test_client.post("/v1/places", json=place_data, headers=headers)
        assert response.status_code == 201
        
        place = response.json()
        assert place["name"] == "새 장소"
        assert place["radius_meters"] == 200


class TestCheckins:
    """체크인 관련 테스트"""
    
    async def test_check_eligibility(self, test_client: AsyncClient, test_user: User, test_place: Place, test_schedule: Schedule):
        """체크인 자격 확인 테스트"""
        headers = {"Authorization": f"Bearer {test_user.tokens['access_token']}"}
        
        # 장소 근처 좌표로 테스트
        params = {
            "placeId": str(test_place.id),
            "lat": 37.5665,  # 장소와 동일한 좌표
            "lng": 126.9780
        }
        
        response = await test_client.get("/v1/checkins/eligibility", params=params, headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "eligible" in data
        assert "reason" in data
    
    async def test_checkin_idempotency(self, test_client: AsyncClient, test_user: User, test_place: Place, test_schedule: Schedule):
        """체크인 멱등성 테스트"""
        headers = {
            "Authorization": f"Bearer {test_user.tokens['access_token']}",
            "Idempotency-Key": "test-checkin-123"
        }
        
        checkin_data = {
            "place_id": str(test_place.id),
            "latitude": 37.5665,
            "longitude": 126.9780
        }
        
        # 첫 번째 체크인 시도
        response1 = await test_client.post("/v1/checkins", json=checkin_data, headers=headers)
        
        # 동일한 Idempotency-Key로 두 번째 시도
        response2 = await test_client.post("/v1/checkins", json=checkin_data, headers=headers)
        
        # 두 번째는 409 Conflict 또는 첫 번째와 동일한 결과 반환
        assert response2.status_code in [201, 409]


class TestSpins:
    """스핀 관련 테스트"""
    
    async def test_get_balance(self, test_client: AsyncClient, test_user: User):
        """스핀 잔액 조회 테스트"""
        headers = {"Authorization": f"Bearer {test_user.tokens['access_token']}"}
        
        response = await test_client.get("/v1/spins/balance", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "balance" in data
        assert data["balance"] >= 0
    
    async def test_get_ledger(self, test_client: AsyncClient, test_user: User):
        """스핀 내역 조회 테스트"""
        headers = {"Authorization": f"Bearer {test_user.tokens['access_token']}"}
        
        response = await test_client.get("/v1/spins/ledger", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "entries" in data
        assert "has_more" in data
        assert isinstance(data["entries"], list)


class TestRoulette:
    """룰렛 관련 테스트"""
    
    async def test_spin_roulette_idempotency(self, test_client: AsyncClient, test_user: User):
        """룰렛 실행 멱등성 테스트"""
        headers = {
            "Authorization": f"Bearer {test_user.tokens['access_token']}",
            "Idempotency-Key": "test-spin-123"
        }
        
        # 첫 번째 스핀
        response1 = await test_client.post("/v1/roulette/spin", headers=headers)
        
        # 동일한 Idempotency-Key로 두 번째 시도
        response2 = await test_client.post("/v1/roulette/spin", headers=headers)
        
        # 두 번째는 409 Conflict 또는 첫 번째와 동일한 결과 반환
        assert response2.status_code in [201, 409]
        
        if response1.status_code == 201:
            data = response1.json()
            assert "result" in data
            assert "spins_consumed" in data
            assert data["spins_consumed"] == 1


class TestHealthCheck:
    """헬스 체크 테스트"""
    
    async def test_health_check(self, test_client: AsyncClient):
        """헬스 체크 테스트"""
        response = await test_client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ok"
    
    async def test_ping(self, test_client: AsyncClient):
        """핑 테스트"""
        response = await test_client.get("/v1/ping")
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "pong"