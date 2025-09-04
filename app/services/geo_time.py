from typing import Tuple, Optional, List
from datetime import datetime, date, time, timedelta
import pytz
from geopy.distance import geodesic
from app.models.place import Place
from app.models.schedule import Schedule
from app.core.config import settings


def calculate_haversine_distance(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """Haversine 공식으로 두 지점 간 거리 계산 (미터)"""
    point1 = (lat1, lon1)
    point2 = (lat2, lon2)
    return geodesic(point1, point2).meters


def is_within_radius(
    user_lat: float, user_lon: float, 
    place_lat: float, place_lon: float, 
    radius_meters: int
) -> Tuple[bool, float]:
    """사용자가 장소 반경 내에 있는지 확인
    
    Returns:
        (within_radius: bool, distance_meters: float)
    """
    distance = calculate_haversine_distance(user_lat, user_lon, place_lat, place_lon)
    return distance <= radius_meters, distance


def get_local_datetime(utc_dt: datetime, timezone_str: str) -> datetime:
    """UTC 시간을 해당 시간대의 로컬 시간으로 변환"""
    utc_dt = utc_dt.replace(tzinfo=pytz.UTC)
    local_tz = pytz.timezone(timezone_str)
    return utc_dt.astimezone(local_tz)


def get_local_date(utc_dt: datetime, timezone_str: str) -> date:
    """UTC 시간을 해당 시간대의 로컬 날짜로 변환"""
    local_dt = get_local_datetime(utc_dt, timezone_str)
    return local_dt.date()


def get_local_time(utc_dt: datetime, timezone_str: str) -> time:
    """UTC 시간을 해당 시간대의 로컬 시간으로 변환"""
    local_dt = get_local_datetime(utc_dt, timezone_str)
    return local_dt.time()


def get_weekday_from_utc(utc_dt: datetime, timezone_str: str) -> int:
    """UTC 시간을 해당 시간대의 요일로 변환 (0=월요일, 6=일요일)"""
    local_dt = get_local_datetime(utc_dt, timezone_str)
    return local_dt.weekday()


def is_within_schedule_window(
    check_time: datetime, 
    schedules: List[Schedule], 
    place_timezone: str
) -> Tuple[bool, Optional[datetime]]:
    """주어진 시간이 스케줄 윈도우 내에 있는지 확인
    
    Args:
        check_time: 체크인 시도 시간 (UTC)
        schedules: 사용자의 스케줄 목록 (특정 날짜 도착 예정)
        place_timezone: 장소의 시간대
    
    Returns:
        (is_valid: bool, next_window_start: Optional[datetime])
    """
    local_dt = get_local_datetime(check_time, place_timezone)
    local_date = local_dt.date()
    local_time = local_dt.time()
    
    # 오늘 날짜의 스케줄 찾기
    today_schedules = [s for s in schedules if s.scheduled_date == local_date]
    
    for schedule in today_schedules:
        # 도착 예정 시간 기준 30분 전부터 30분 후까지
        arrival_time = schedule.arrival_time
        
        # 30분 전부터 30분 후까지 체크인 허용
        window_start = (datetime.combine(date.today(), arrival_time) - timedelta(minutes=30)).time()
        window_end = (datetime.combine(date.today(), arrival_time) + timedelta(minutes=30)).time()
        
        # 자정을 넘나드는 경우 처리 (예: 23:40 도착예정시 23:10~00:40 허용)
        if window_start > window_end:  # 자정을 넘나드는 경우
            if local_time >= window_start or local_time <= window_end:
                return True, None
        else:
            if window_start <= local_time <= window_end:
                return True, None
    
    # 다음 가능한 시간 윈도우 찾기
    next_window = find_next_schedule_window(check_time, schedules, place_timezone)
    return False, next_window


def find_next_schedule_window(
    current_time: datetime,
    schedules: List[Schedule], 
    place_timezone: str
) -> Optional[datetime]:
    """다음 가능한 스케줄 윈도우 시작 시간 찾기 (UTC)"""
    if not schedules:
        return None
    
    local_dt = get_local_datetime(current_time, place_timezone)
    local_tz = pytz.timezone(place_timezone)
    
    # 현재 시간 이후의 스케줄들을 시간 순으로 정렬
    upcoming_schedules = []
    
    for schedule in schedules:
        # 스케줄의 윈도우 시작 시간 (도착 예정시간 30분 전)
        schedule_datetime = datetime.combine(schedule.scheduled_date, schedule.arrival_time)
        window_start = schedule_datetime - timedelta(minutes=30)
        
        # timezone-naive로 비교
        local_dt_naive = local_dt.replace(tzinfo=None)
        
        # 현재 시간 이후인 스케줄만 포함
        if window_start > local_dt_naive:
            upcoming_schedules.append((window_start, schedule))
    
    if not upcoming_schedules:
        return None
    
    # 가장 가까운 스케줄의 윈도우 시작 시간
    next_window_start = min(upcoming_schedules, key=lambda x: x[0])[0]
    
    # 로컬 시간을 UTC로 변환
    local_window_start = local_tz.localize(next_window_start)
    utc_window_start = local_window_start.astimezone(pytz.UTC)
    
    return utc_window_start.replace(tzinfo=None)


def calculate_spin_rewards(
    check_time: datetime,
    schedule: Schedule,
    place_timezone: str
) -> int:
    """도착 시간에 따른 룰렛 기회 계산
    
    Args:
        check_time: 체크인 시간 (UTC)
        schedule: 해당하는 스케줄
        place_timezone: 장소 시간대
    
    Returns:
        룰렛 기회 횟수 (1 또는 2)
    """
    local_dt = get_local_datetime(check_time, place_timezone)
    local_time = local_dt.time()
    
    arrival_time = schedule.arrival_time
    
    # 도착 예정시간 이전이면 2회, 이후면 1회
    if local_time <= arrival_time:
        return 2  # 지각 안함: 2회
    else:
        return 1  # 지각함: 1회


def check_schedule_eligibility(
    user_lat: float, 
    user_lon: float,
    check_time: datetime,
    place: Place,
    schedules: List[Schedule]
) -> Tuple[bool, str, Optional[float], Optional[datetime], Optional[int]]:
    """체크인 자격 확인
    
    Returns:
        (eligible: bool, reason: str, distance: Optional[float], next_time: Optional[datetime], spin_rewards: Optional[int])
    """
    # 1. 위치 확인 (고정 반경 사용)
    within_radius, distance = is_within_radius(
        user_lat, user_lon, place.latitude, place.longitude, settings.CHECKIN_RADIUS_METERS
    )
    
    if not within_radius:
        return False, "LOCATION_TOO_FAR", distance, None, None
    
    # 2. 시간 윈도우 확인
    within_window, next_window = is_within_schedule_window(
        check_time, schedules, place.timezone
    )
    
    if not within_window:
        return False, "TIME_WINDOW_CLOSED", distance, next_window, None
    
    # 3. 해당하는 스케줄을 찾아서 룰렛 기회 계산
    local_dt = get_local_datetime(check_time, place.timezone)
    local_date = local_dt.date()
    
    matching_schedule = None
    for schedule in schedules:
        if schedule.scheduled_date == local_date:
            matching_schedule = schedule
            break
    
    spin_rewards = None
    if matching_schedule:
        spin_rewards = calculate_spin_rewards(check_time, matching_schedule, place.timezone)
    
    return True, "ELIGIBLE", distance, None, spin_rewards