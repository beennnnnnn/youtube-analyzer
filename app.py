import streamlit as st
import pandas as pd
from googleapiclient.discovery import build
import io
from datetime import datetime, timedelta
from collections import Counter
import re

# 페이지 설정
st.set_page_config(page_title="유튜브 전략 분석 마스터 v4.0", layout="wide")

# --- 1. 추천 테마 설정 ---
THEMES = {
    "👴 시니어/썰/국뽕": ["노후 준비", "소름 돋는 실화 썰", "한국 자부심 국뽕", "부모님 건강"],
    "⚔️ 무협/웹툰/스토리": ["무협지 리뷰", "웹툰 추천", "먼치킨 애니 요약", "무협지 세계관"],
    "🇯🇵 일본/지브리 감성": ["日本の風景 lofi", "ジブリ風 BGM", "일본 브이로그", "Tokyo Street View"],
    "💃 K-pop/아이돌/SIA": ["Kpop idol AI", "SIA 아이돌", "신인 아이돌 분석", "아이돌 챌린지"]
}

# --- 2. 데이터 전략 가이드 (공지사항) ---
with st.expander("📖 💡 수익화 데이터 전략 (Data Strategy) 가이드", expanded=True):
    st.markdown("""
    ### 🎯 이 도구의 핵심 활용법
    1. **알고리즘 분석:** 테마 선택 시 **"구독자 대비 조회수 300% 이상"**인 영상을 우선 정렬합니다. 이는 해당 시장의 '치트키' 제목입니다.
    2. **반응도 체크:** **좋아요 비율(3~5%)**이 높은 영상은 시청 지속 시간이 길어 수익 창출에 유리합니다.
    3. **키워드 패턴:** 하단의 **'키워드 빈도 분석'**을 통해 썸네일에 반드시 넣어야 할 단어를 추출하세요.
    """)

st.title("🚀 유튜브 글로벌 트렌드 및 키워드 분석기")
st.markdown("---")

# --- 3. 사이드바 설정 ---
with st.sidebar:
    st.header("⚙️ 검색 및 필터 설정")
    user_api_key = st.text_input("YouTube API Key", type="password")
    
    selected_theme = st.selectbox("프로젝트 테마", ["직접 입력"] + list(THEMES.keys()))
    keyword = st.text_input("검색 키워드", value=THEMES[selected_theme][0] if selected_theme != "직접 입력" else "")
    
    date_range = st.selectbox("업로드 기간", ["최근 7일", "최근 1일", "최근 30일", "전체"])
    
    st.markdown("---")
    st.subheader("🧪 전략 필터")
    min_like_ratio = st.slider("최소 반응도(좋아요) (%)", 0.0, 10.0, 2.0)
    max_results = st.slider("분석 데이터 개수", 10, 100, 50)
    
    search_button = st.button("🔍 데이터 전략 분석 시작")

# --- 4. 데이터 분석 로직 ---
if search_button:
    if not user_api_key or not keyword:
        st.error("⚠️ API 키와 키워드를 입력해주세요.")
    else:
        try:
            youtube = build('youtube', 'v3', developerKey=user_api_key)
            
            published_after = None
            if date_range == "최근 1일":
                published_after = (datetime.utcnow() - timedelta(days=1)).isoformat() + "Z"
            elif date_range == "최근 7일":
                published_after = (datetime.utcnow() - timedelta(days=7)).isoformat() + "Z"
            elif date_range == "최근 30일":
                published_after = (datetime.utcnow() - timedelta(days=30)).isoformat() + "Z"

            search_request = youtube.search().list(
                q=keyword, part='snippet', maxResults=max_results, type='video',
                publishedAfter=published_after, order='relevance'
            ).execute()

            video_data = []
            all_titles = ""

            with st.spinner('황금 키워드와 영상을 추출 중입니다...'):
                for item in search_request['items']:
                    v_id = item['id']['videoId']
                    snip = item['snippet']
                    all_titles += " " + snip['title'] # 키워드 분석용

                    v_stats = youtube.videos().list(part='statistics', id=v_id).execute()['items'][0]['statistics']
                    c_stats = youtube.channels().list(part='statistics', id=snip['channelId']).execute()['items'][0]['statistics']

                    v_count = int(v_stats.get('viewCount', 0))
                    s_count = int(c_stats.get('subscriberCount', 1)) # 0 나누기 방지
                    l_count = int(v_stats.get('likeCount', 0))
                    
                    v_per_s = round((v_count / s_count * 100), 1)
                    l_per_v = round((l_count / v_count * 100), 1) if v_count > 0 else 0

                    if l_per_v >= min_like_ratio:
                        video_data.append({
                            '이미지': snip['thumbnails']['default']['url'],
                            '채널명': snip['channelTitle'],
                            '제목': snip['title'],
                            '업로드': snip['publishedAt'][:10],
                            '조회수': v_count,
                            '구독자': s_count,
                            '구독자대비조회수(%)': v_per_s,
                            '좋아요(%)': l_per_v,
                            '링크': f"https://youtu.be/{v_id}"
                        })

            df = pd.DataFrame(video_data)
            
            if not df.empty:
                # 결과 정렬
                df = df.sort_values(by='구독자대비조회수(%)', ascending=False)

                # --- 5. 키워드 빈도 분석 ---
                # 한글/영어 단어만 추출 (2글자 이상)
                words = re.findall(r'[가-힣a-zA-Z]{2,}', all_titles)
                word_counts = Counter(words).most_common(15)
                word_df = pd.DataFrame(word_counts, columns=['키워드', '빈도수'])

                # 시각화 레이아웃
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.subheader("📋 벤치마킹 대상 영상 리스트")
                    st.data_editor(df, column_config={
                        "이미지": st.column_config.ImageColumn(),
                        "링크": st.column_config.LinkColumn()
                    }, hide_index=True, use_container_width=True)

                with col2:
                    st.subheader("📊 핵심 키워드 빈도")
                    st.bar_chart(word_df.set_index('키워드'))
                    st.table(word_df)

                # 엑셀 다운로드
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df.to_excel(writer, index=False)
                st.download_button("📥 전체 분석 결과 엑셀 다운로드", output.getvalue(), f"{keyword}_analysis.xlsx")
            else:
                st.warning("조건에 맞는 데이터가 없습니다.")

        except Exception as e:
            st.error(f"오류 발생: {e}")
