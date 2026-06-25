# AlphaHelix Strategy: TQQQ·SOXL 무한매수법
# ════════════════════════════════════════════════════════
# 전략 유형: 무한매수법 (Infinite Buying · LOC 분할매수)
# 실행 엔진: analytics/app/backtest/infinite_buying.py (vectorbt 기반 · 452 LOC) — 아래는 그 핵심 규칙
TICKERS         = ["TQQQ", "SOXL"]
SPLIT           = 30        # 분할 횟수 — 시드를 N등분해 매 거래일 1회분 매수
TAKE_PROFIT_PCT = 10        # 평단 대비 익절 목표 수익률(%)
LOC_OFFSET_PCT  = 12        # 평단보다 비싸도 매수 허용하는 상한(%)
INITIAL_CAPITAL = 50000000
FEES, SLIPPAGE  = 0.0025, 0.001     # KIS 해외주식 수수료 0.25% + 슬리피지 0.10%

def run(prices):
    for ticker in TICKERS:
        close  = prices[ticker]            # 일별 종가 시퀀스
        budget = INITIAL_CAPITAL / SPLIT   # 1회분 매수 예산
        cash, qty, avg, cycle = INITIAL_CAPITAL, 0.0, 0.0, 0   # 잔고/수량/평단/회차
        for px in close:                   # 매 거래일 종가 기준
            # 1) 익절 — 평단 대비 +TAKE_PROFIT_PCT 도달 → 전량 매도 후 사이클 리셋
            if qty > 0 and px >= avg * (1 + TAKE_PROFIT_PCT / 100):
                cash += qty * px * (1 - FEES - SLIPPAGE)
                qty, avg, cycle = 0.0, 0.0, 0

            # 2) 분할 매수 — 시드 미소진(cycle < SPLIT) 시에만
            elif cycle < SPLIT and cash >= budget:
                if avg == 0 or px <= avg:                       # 평단 이하 → 1.0회분 (LOC 평단매수)
                    spend = budget
                elif px <= avg * (1 + LOC_OFFSET_PCT / 100):    # 평단~밴드 → 0.5회분 (LOC 큰수매수)
                    spend = budget * 0.5
                else:                                           # 밴드 밖 → 매수 없음
                    spend = 0.0
                if spend > 0:
                    fill    = px * (1 + SLIPPAGE)
                    buy_qty = spend / (fill * (1 + FEES))
                    avg     = (avg * qty + fill * buy_qty) / (qty + buy_qty)
                    qty    += buy_qty
                    cash   -= spend
                    cycle  += 1
            # 3) 시드 소진 → 추가매수 중단하고 익절 신호 대기
