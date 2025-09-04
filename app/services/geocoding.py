import httpx
import asyncio
from typing import Optional, Tuple
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class KakaoGeocodingService:
    """카카오맵 API를 사용한 지오코딩 서비스"""
    
    def __init__(self):
        self.api_key = settings.KAKAO_REST_API_KEY
        self.base_url = "https://dapi.kakao.com/v2/local"
    
    def _get_headers(self) -> dict:
        """API 요청 헤더 생성"""
        if not self.api_key:
            raise ValueError("카카오맵 REST API 키가 설정되지 않았습니다")
        
        return {
            "Authorization": f"KakaoAK {self.api_key}",
            "Content-Type": "application/json"
        }
    
    async def address_to_coordinates(self, address: str) -> Optional[Tuple[float, float]]:
        """
        주소를 위도/경도 좌표로 변환
        
        Returns:
            (latitude, longitude) 또는 None
        """
        try:
            url = f"{self.base_url}/search/address.json"
            params = {"query": address}
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url, 
                    params=params, 
                    headers=self._get_headers(),
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if data.get("documents"):
                        # 첫 번째 결과 사용
                        doc = data["documents"][0]
                        latitude = float(doc["y"])
                        longitude = float(doc["x"])
                        
                        logger.info(f"Kakao geocoding successful: '{address}' -> ({latitude}, {longitude})")
                        return (latitude, longitude)
                    else:
                        logger.warning(f"No results for address: {address}")
                        return None
                else:
                    logger.error(f"Kakao geocoding API error: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Kakao geocoding error for address '{address}': {e}")
            return None
    
    async def search_keyword(self, keyword: str, latitude: float = None, longitude: float = None) -> Optional[dict]:
        """
        키워드로 장소 검색 (선택사항)
        """
        try:
            url = f"{self.base_url}/search/keyword.json"
            params = {"query": keyword}
            
            if latitude and longitude:
                params["x"] = longitude
                params["y"] = latitude
                params["radius"] = 1000  # 1km 반경
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url, 
                    params=params, 
                    headers=self._get_headers(),
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data
                else:
                    logger.error(f"Kakao keyword search error: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Kakao keyword search error: {e}")
            return None


# 싱글톤 인스턴스
geocoding_service = KakaoGeocodingService()