import streamlit as st
from datetime import datetime
from div_core import DividendAnalysis
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# 페이지 설정
st.set_page_config(page_title="Dividend Analysis", layout="wide")

# 사이드바 설정
with st.sidebar:
    st.title("설정")
    ticker = st.text_input("티커 입력", value="AAPL")
    analysis_date = st.date_input("분석 날짜", value=datetime.now())
    
    if st.button("분석 실행"):
        try:
            # DividendAnalysis 객체 생성
            div_analysis = DividendAnalysis(
                ticker=ticker,
                dividend_path="dividends.h5"
            )
            
            # 분석 결과
            st.success(f"{ticker} 분석이 완료되었습니다!")
            
            # 메인 컨텐츠
            st.title(f"{ticker} Dividend Analysis")
            
            # 주요 지표 표시
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("현재 가격", f"${div_analysis.price.iloc[-1, 0]:,.2f}")
            with col2:
                st.metric("배당 수익률", f"{div_analysis.dividend_yield():.2%}")
            with col3:
                st.metric("배당 성장률", f"{div_analysis.dividend_growth_rate():.2%}")
            
            # 차트 표시
            st.subheader("배당금과 주가")
            fig = go.Figure()
            
            # 주가 차트
            fig.add_trace(
                go.Scatter(
                    x=div_analysis.price.index,
                    y=div_analysis.price['Close'],
                    name="주가",
                    yaxis="y1"
                )
            )
            
            # 배당금 차트
            fig.add_trace(
                go.Scatter(
                    x=div_analysis.dividend.index,
                    y=div_analysis.dividend['Dividend'],
                    name="배당금",
                    yaxis="y2"
                )
            )
            
            # 차트 레이아웃 설정
            fig.update_layout(
                title=f"{ticker} 주가와 배당금",
                yaxis=dict(title="주가 ($)", side="left"),
                yaxis2=dict(title="배당금 ($)", side="right", overlaying="y"),
                xaxis=dict(title="날짜"),
                legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # 연간 배당금 표시
            st.subheader("연간 배당금")
            yearly_div = div_analysis.get_yearly_dividends()
            st.bar_chart(yearly_div)
            
        except Exception as e:
            st.error(f"오류 발생: {str(e)}")

# 초기 화면
st.title("Dividend Analysis")
if not ticker:
    st.info("사이드바에서 티커를 입력하고 분석을 실행해주세요!")
