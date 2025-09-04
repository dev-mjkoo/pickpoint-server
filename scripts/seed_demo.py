#!/usr/bin/env python3
"""
데모 데이터 시드 스크립트
demo@pickpoint.app / demo1234 사용자 생성 및 샘플 장소/스케줄 추가
"""
import asyncio
import sys
import os
from datetime import time

# 프로젝트 루트를 Python 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import AsyncSessionLocal, engine
from app.models.user import User
from app.models.place import Place
from app.models.schedule import Schedule
from app.core.security import get_password_hash, create_token_pair
from sqlalchemy import select


async def create_demo_user():
    """데모 사용자 생성"""
    async with AsyncSessionLocal() as db:
        # 기존 사용자 확인
        result = await db.execute(
            select(User).where(User.email == "demo@pickpoint.app")
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            print("✅ 데모 사용자가 이미 존재합니다.")
            return existing_user
        
        # 새 데모 사용자 생성
        demo_user = User(
            email="demo@pickpoint.app",
            name="데모 사용자",
            hashed_password=get_password_hash("demo1234"),
            is_active=True,
            spins_balance=5  # 초기 스핀 5개 제공
        )
        
        db.add(demo_user)
        await db.commit()
        await db.refresh(demo_user)
        
        print("✅ 데모 사용자 생성 완료")
        print(f"   이메일: demo@pickpoint.app")
        print(f"   비밀번호: demo1234")
        print(f"   초기 스핀: 5개")
        
        return demo_user


async def create_sample_places():
    """샘플 장소들 생성"""
    async with AsyncSessionLocal() as db:
        sample_places = [
            {
                "name": "스타벅스 강남점",
                "description": "강남역 근처의 인기 커피숍",
                "latitude": 37.4979,
                "longitude": 127.0276,
                "radius_meters": 100,
                "timezone": "Asia/Seoul"
            },
            {
                "name": "코엑스몰",
                "description": "삼성동 대형 쇼핑몰",
                "latitude": 37.5115,
                "longitude": 127.0595,
                "radius_meters": 200,
                "timezone": "Asia/Seoul"
            },
            {
                "name": "한강공원 반포지구",
                "description": "한강 반포지구 공원",
                "latitude": 37.5184,
                "longitude": 126.9969,
                "radius_meters": 300,
                "timezone": "Asia/Seoul"
            }
        ]
        
        created_places = []
        
        for place_data in sample_places:
            # 기존 장소 확인 (이름으로)
            result = await db.execute(
                select(Place).where(Place.name == place_data["name"])
            )
            existing_place = result.scalar_one_or_none()
            
            if existing_place:
                print(f"✅ '{place_data['name']}' 장소가 이미 존재합니다.")
                created_places.append(existing_place)
                continue
            
            # 새 장소 생성
            new_place = Place(**place_data)
            db.add(new_place)
            await db.commit()
            await db.refresh(new_place)
            
            print(f"✅ '{place_data['name']}' 장소 생성 완료")
            created_places.append(new_place)
        
        return created_places


async def create_sample_schedules(places):
    """샘플 스케줄들 생성"""
    async with AsyncSessionLocal() as db:
        for place in places:
            # 기존 스케줄 확인
            result = await db.execute(
                select(Schedule).where(Schedule.place_id == place.id)
            )
            existing_schedules = result.scalars().all()
            
            if existing_schedules:
                print(f"✅ '{place.name}'의 스케줄이 이미 존재합니다.")
                continue
            
            # 기본 스케줄: 평일 9시-18시, 주말 10시-20시
            weekday_schedules = [
                # 월-금 (0-4)
                Schedule(
                    place_id=place.id,
                    day_of_week=day,
                    start_time=time(9, 0),
                    end_time=time(18, 0),
                    grace_minutes=10
                )
                for day in range(5)  # 월요일부터 금요일
            ]
            
            weekend_schedules = [
                # 토-일 (5-6)
                Schedule(
                    place_id=place.id,
                    day_of_week=day,
                    start_time=time(10, 0),
                    end_time=time(20, 0),
                    grace_minutes=15
                )
                for day in [5, 6]  # 토요일, 일요일
            ]
            
            all_schedules = weekday_schedules + weekend_schedules
            
            for schedule in all_schedules:
                db.add(schedule)
            
            await db.commit()
            print(f"✅ '{place.name}' 스케줄 생성 완료 (평일 9-18시, 주말 10-20시)")


async def print_demo_token(user):
    """데모 사용자 토큰 출력"""
    tokens = create_token_pair(str(user.id))
    
    print("\n" + "="*80)
    print("🎯 데모 사용자 토큰 정보")
    print("="*80)
    print(f"Access Token:")
    print(f"{tokens['access_token']}")
    print(f"\nRefresh Token:")
    print(f"{tokens['refresh_token']}")
    print("\n💡 이 토큰을 사용해서 API를 테스트하세요!")
    print("   - FastAPI Docs: http://localhost:8000/docs")
    print("   - Authorization 헤더: Bearer <access_token>")
    print("="*80)


async def main():
    """메인 함수"""
    print("🚀 PickPoint 데모 데이터 시드 시작...")
    
    try:
        # 1. 데모 사용자 생성
        user = await create_demo_user()
        
        # 2. 샘플 장소들 생성
        places = await create_sample_places()
        
        # 3. 샘플 스케줄들 생성
        await create_sample_schedules(places)
        
        # 4. 데모 토큰 출력
        await print_demo_token(user)
        
        print("\n✅ 데모 데이터 시드 완료!")
        print(f"   생성된 장소: {len(places)}개")
        print(f"   사용자: demo@pickpoint.app (pw: demo1234)")
        
    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())