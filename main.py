import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# 1. FastAPI 앱 인스턴스 생성
app = FastAPI()

# ---------------------------------------------------------
# [시나리오 데이터] 제품 사양 및 가짜 시장 뉴스 (New)
# ---------------------------------------------------------

# 1) 제품별 핵심 원자재 매핑 (사양서 기준)
product_materials = {
    "FC-HV-100": ["연동선(Copper)", "XLPE(가교폴리에틸렌)"], 
    "FC-HV-200": ["알루미늄(Aluminum)", "XLPE(가교폴리에틸렌)"], 
    "FC-LV-50":  ["연동선(Copper)", "PVC 절연체"]
}

# 2) 원자재별 시장 동향 (가짜 뉴스 - LLM 추론용)
market_trends = {
    "연동선": (
        "🔴 [구리/Copper] 가격 급등 및 수급 불안\n"
        "2024년 2월 런던금속거래소(LME) 기준 구리 가격이 톤당 9,200달러를 돌파했습니다. "
        "칠레 광산 파업 장기화로 인해 구리 원자재 수급이 매우 어려워져, "
        "해당 자재를 사용하는 제품(FC-HV-100 등)의 생산이 지연되고 있습니다."
    ),
    "알루미늄": (
        "🟢 [알루미늄/Aluminum] 가격 안정세\n"
        "알루미늄 가격은 전분기 대비 보합세를 유지하고 있습니다. "
        "글로벌 공급망이 원활하여 자재 수급에 전혀 문제가 없습니다."
    ),
    "XLPE": (
        "🟡 [XLPE] 유가 상승 영향\n"
        "국제 유가 상승으로 단가가 소폭 인상되었으나, 재고는 충분합니다."
    ),
    "PVC": (
        "🟠 [PVC] 환경 규제 강화\n"
        "친환경 규제로 단가가 인상되었으나 물량 확보에는 문제 없습니다."
    )
}

# 3. 가상의 사내 DB (메모리 저장소)
# ★ 실습을 위해 FC-HV-100 재고를 5개로 줄였습니다!
inventory_db = {
    "FC-HV-100": {"name": "고압케이블 100", "stock": 5},    # 🚨 재고 부족 (시나리오 시작점)
    "FC-HV-200": {"name": "초고압케이블 200", "stock": 120}, # 넉넉함
    "FC-LV-50":  {"name": "저압케이블 50", "stock": 1000}    # 넉넉함
}

# ---------------------------------------------------------
# [데이터 모델 정의]
# ---------------------------------------------------------

class UsageRequest(BaseModel):
    product_id: str
    amount: int

class SearchRequest(BaseModel): # 검색용 모델 추가
    query: str

# ---------------------------------------------------------
# [API 엔드포인트]
# ---------------------------------------------------------

# [루트 경로]
@app.get("/")
def read_root():
    return {"message": "✅ 퓨처케이블 자재관리 & 통합 검색 서버 정상 가동 중"}

# [API 1] 통합 검색 (NEW - 시나리오 핵심)
# 사용법: POST /search {"query": "FC-HV-100 원자재 동향"}
@app.post("/search")
def mock_search(request: SearchRequest):
    print(f"🔎 검색 요청 들어옴: {request.query}")
    query = request.query.replace(" ", "") # 공백 제거 비교
    
    results = []
    
    # 로직 1: 제품명으로 검색 시 -> 원자재 정보를 찾아서 넣어줌
    found_product = False
    for pid, materials in product_materials.items():
        if pid in request.query.upper():
            found_product = True
            results.append(f"✅ [{pid} 제품 원자재 분석]")
            for mat in materials:
                # '연동선(Copper)' -> '연동선' 키워드로 뉴스 찾기
                key = mat.split("(")[0]
                trend = market_trends.get(key, "특이사항 없음")
                results.append(f"- 자재명: {mat}\n- 동향: {trend}")
    
    # 로직 2: 원자재명(구리, 알루미늄 등)으로 직접 검색 시
    if not found_product:
        for mat_key, trend in market_trends.items():
            if mat_key in query or ("구리" in query and "연동선" == mat_key):
                results.append(f"📰 [{mat_key} 시장 속보]\n{trend}")

    # 결과가 없을 때
    if not results:
        return {"results": [{"content": "관련 제품이나 원자재 정보를 찾을 수 없습니다.", "url": "internal-db"}]}
    
    final_content = "\n\n".join(results)
    return {"results": [{"content": final_content, "url": "https://future-cable-news.com"}]}


# [API 2] 재고 조회 (GET)
@app.get("/stock/{product_id}")
def get_stock(product_id: str):
    product = inventory_db.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="해당 상품 코드가 존재하지 않습니다.")
    return product

# [API 3] 재고 차감 (POST)
@app.post("/stock/use")
def use_stock(request: UsageRequest):
    product_id = request.product_id
    
    if product_id not in inventory_db:
        raise HTTPException(status_code=404, detail="상품 없음")
    
    current_stock = inventory_db[product_id]["stock"]
    if current_stock < request.amount:
        return {"status": "error", "message": f"재고 부족! (현재: {current_stock})"}
    
    inventory_db[product_id]["stock"] -= request.amount
    remaining = inventory_db[product_id]["stock"]
    
    return {
        "status": "success", 
        "message": f"{request.amount}개 차감 완료.",
        "remaining_stock": remaining
    }

# 🚀 메인 실행부
if __name__ == "__main__":
    print("⚡ 퓨처케이블 통합 서버를 시작합니다...")
    print("👉 접속 주소: http://localhost:8095")
    print("👉 Swagger: http://localhost:8095/docs")
    
    # 강사님 환경에 맞춰 8095 포트 유지
    uvicorn.run(app, host="0.0.0.0", port=8095)