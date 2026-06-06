"""Deterministic mock data provider.

Returns realistic but clearly fake data. All data_mode values are MOCK.
No network calls. Unknown tickers get a generic fallback.
"""
from __future__ import annotations

from datetime import datetime, timezone

from src.data_layer.providers import DataProvider
from src.schemas import DataMode, FilingEvent, MarketSnapshot, NewsEvent, SocialEvent

# Fixed reference datetime for determinism
_REF = datetime(2026, 6, 4, 20, 0, 0, tzinfo=timezone.utc)


def _dt(days_ago: int = 0, hours_ago: int = 0) -> datetime:
    from datetime import timedelta
    return _REF - timedelta(days=days_ago, hours=hours_ago)


# ── Per-ticker mock data catalogue ────────────────────────────────────────────

_MARKET_DATA: dict[str, dict] = {
    "TSLA": dict(last_price=245.00, prev_close=238.50, change_pct=2.73,
                 volume=92_000_000, avg_volume_20d=88_000_000, ma50=228.00, atr_14=12.50),
    "NVDA": dict(last_price=1085.00, prev_close=1072.00, change_pct=1.21,
                 volume=45_000_000, avg_volume_20d=42_000_000, ma50=980.00, atr_14=28.00),
    "AAPL": dict(last_price=189.00, prev_close=187.50, change_pct=0.80,
                 volume=65_000_000, avg_volume_20d=60_000_000, ma50=183.00, atr_14=4.50),
    "MSFT": dict(last_price=415.00, prev_close=413.00, change_pct=0.48,
                 volume=25_000_000, avg_volume_20d=22_000_000, ma50=400.00, atr_14=8.00),
    "SPY": dict(last_price=540.00, prev_close=537.00, change_pct=0.56,
                volume=85_000_000, avg_volume_20d=80_000_000, ma50=520.00, atr_14=6.00),
    "QQQ": dict(last_price=460.00, prev_close=457.00, change_pct=0.66,
                volume=55_000_000, avg_volume_20d=50_000_000, ma50=440.00, atr_14=8.50),
}

_NEWS_DATA: dict[str, list[dict]] = {
    "TSLA": [
        dict(headline="[MOCK] Tesla Q2交付量超预期，达50万辆",
             summary="特斯拉报告Q2交付量创历史新高，分析师预期为47万辆。管理层将增长归功于上海工厂产能提升。",
             source="MockFinanceDaily", published_at=_dt(1), importance_score=0.85, sentiment_score=0.70),
        dict(headline="[MOCK] 特斯拉CEO社交媒体言论引发争议",
             summary="CEO近期在社交媒体的发言导致部分机构投资者表达关切，分析师警告执行层风险上升。",
             source="MockMarketWatch", published_at=_dt(2), importance_score=0.60, sentiment_score=-0.40),
    ],
    "NVDA": [
        dict(headline="[MOCK] 英伟达H100订单积压延伸至2027年",
             summary="数据中心AI加速芯片需求持续旺盛，主要云厂商已锁定长期供货合同。",
             source="MockTechCrunch", published_at=_dt(1), importance_score=0.90, sentiment_score=0.80),
        dict(headline="[MOCK] 英伟达市值集中度风险引关注",
             summary="多家机构报告指出英伟达在AI指数中权重过高，估值溢价达历史极值。",
             source="MockRiskReport", published_at=_dt(3), importance_score=0.65, sentiment_score=-0.30),
    ],
    "AAPL": [
        dict(headline="[MOCK] 苹果服务收入同比增长18%",
             summary="App Store、Apple Music和iCloud订阅用户数量持续增长，服务业务毛利率达72%。",
             source="MockAppleInsider", published_at=_dt(1), importance_score=0.75, sentiment_score=0.60),
        dict(headline="[MOCK] 欧盟对苹果App Store政策展开新调查",
             summary="欧盟监管机构正式启动调查，涉及苹果是否违反数字市场法相关规定。",
             source="MockRegulatoryNews", published_at=_dt(4), importance_score=0.70, sentiment_score=-0.50),
    ],
    "MSFT": [
        dict(headline="[MOCK] 微软Azure AI收入季环比增长22%",
             summary="企业级AI助手Copilot渗透率持续提升，带动Azure云服务高增长。",
             source="MockCloudNews", published_at=_dt(2), importance_score=0.80, sentiment_score=0.70),
    ],
    "SPY": [
        dict(headline="[MOCK] 美联储暗示年内降息窗口收窄",
             summary="联储官员最新讲话显示降息路径较市场预期更为谨慎，债券市场出现重新定价。",
             source="MockFedWatch", published_at=_dt(1), importance_score=0.85, sentiment_score=-0.20),
    ],
    "QQQ": [
        dict(headline="[MOCK] 纳斯达克科技七巨头估值分化加剧",
             summary="分析师指出头部科技股之间的基本面差异扩大，指数内部权重集中度创新高。",
             source="MockIndexReport", published_at=_dt(2), importance_score=0.70, sentiment_score=-0.10),
    ],
}

_SOCIAL_DATA: dict[str, list[dict]] = {
    "TSLA": [
        dict(author="@MockAnalyst_A", text_summary="[MOCK] $TSLA 交付数据强劲，短期做多情绪高涨，但估值已反映大部分利好。",
             published_at=_dt(0, 6), importance_score=0.60),
        dict(author="@MockTrader_B", text_summary="[MOCK] $TSLA CEO风险是我持续关注的尾部风险，仓位不宜过重。",
             published_at=_dt(1, 3), importance_score=0.45),
    ],
    "NVDA": [
        dict(author="@MockQuant_C", text_summary="[MOCK] $NVDA 基本面出色但PE已超过历史均值2个标准差，需警惕均值回归。",
             published_at=_dt(0, 4), importance_score=0.70),
    ],
    "AAPL": [
        dict(author="@MockFund_D", text_summary="[MOCK] $AAPL 服务增长亮眼，但监管风险压制向上空间，维持中性。",
             published_at=_dt(1, 8), importance_score=0.55),
    ],
    "MSFT": [
        dict(author="@MockAI_Watcher", text_summary="[MOCK] $MSFT Copilot商业化节奏好于预期，AI基建故事最为确定。",
             published_at=_dt(0, 12), importance_score=0.65),
    ],
    "SPY": [
        dict(author="@MockMacro_E", text_summary="[MOCK] 降息预期下修，$SPY短期承压，关注250日均线支撑。",
             published_at=_dt(1, 2), importance_score=0.60),
    ],
    "QQQ": [
        dict(author="@MockIndex_F", text_summary="[MOCK] $QQQ权重过度集中于少数个股，建议适度分散。",
             published_at=_dt(2, 0), importance_score=0.50),
    ],
}

_FILING_DATA: dict[str, list[dict]] = {
    "TSLA": [
        dict(form_type="8-K", filed_at=_dt(5),
             summary="[MOCK] 特斯拉公告Q2生产及交付数据，数据好于市场预期。",
             risk_flags=["CEO_SOCIAL_MEDIA_RISK", "VALUATION_CONCENTRATION"]),
    ],
    "NVDA": [
        dict(form_type="10-K", filed_at=_dt(30),
             summary="[MOCK] 英伟达年度报告披露AI芯片需求强劲，供应链紧张风险已部分缓解。",
             risk_flags=["VALUATION_CONCENTRATION", "EXPORT_CONTROL_RISK"]),
    ],
    "AAPL": [
        dict(form_type="10-Q", filed_at=_dt(45),
             summary="[MOCK] 苹果季度报告显示服务业务超预期，硬件需求稳健。",
             risk_flags=["REGULATORY_RISK_EU", "PLATFORM_COMPETITION"]),
    ],
    "MSFT": [
        dict(form_type="10-Q", filed_at=_dt(40),
             summary="[MOCK] 微软季报：Azure增速加速，AI基础设施投入持续加大。",
             risk_flags=["CAPEX_ESCALATION"]),
    ],
    "SPY": [],
    "QQQ": [],
}

_FALLBACK_MARKET = dict(last_price=100.0, prev_close=99.0, change_pct=1.01,
                         volume=1_000_000, avg_volume_20d=900_000, ma50=95.0, atr_14=3.0)


class MockDataProvider(DataProvider):
    """Returns deterministic mock data. No network calls."""

    def get_market_snapshot(self, ticker: str) -> MarketSnapshot:
        t = ticker.upper()
        d = _MARKET_DATA.get(t, _FALLBACK_MARKET)
        return MarketSnapshot(
            ticker=t,
            last_price=d["last_price"],
            prev_close=d.get("prev_close"),
            change_pct=d.get("change_pct"),
            volume=d.get("volume"),
            avg_volume_20d=d.get("avg_volume_20d"),
            ma50=d.get("ma50"),
            atr_14=d.get("atr_14"),
            data_mode=DataMode.MOCK,
            fetched_at=_REF,
        )

    def get_news_events(self, ticker: str) -> list[NewsEvent]:
        t = ticker.upper()
        items = _NEWS_DATA.get(t, [
            dict(headline=f"[MOCK] {t} 无重要新闻事件",
                 summary=f"暂无关于 {t} 的重要新闻。数据为模拟生成。",
                 source="MockFallback", published_at=_dt(1),
                 importance_score=0.20, sentiment_score=0.00)
        ])
        return [
            NewsEvent(ticker=t, data_mode=DataMode.MOCK, **item)
            for item in items
        ]

    def get_social_events(self, ticker: str) -> list[SocialEvent]:
        t = ticker.upper()
        items = _SOCIAL_DATA.get(t, [
            dict(author="@MockFallback", text_summary=f"[MOCK] {t} 社交媒体暂无显著动态。",
                 published_at=_dt(1), importance_score=0.15)
        ])
        return [
            SocialEvent(mentioned_tickers=[t], data_mode=DataMode.MOCK, **item)
            for item in items
        ]

    def get_filing_events(self, ticker: str) -> list[FilingEvent]:
        t = ticker.upper()
        items = _FILING_DATA.get(t, [])
        return [
            FilingEvent(ticker=t, data_mode=DataMode.MOCK, **item)
            for item in items
        ]
