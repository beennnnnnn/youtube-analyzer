import streamlit as st
import pandas as pd
from googleapiclient.discovery import build
import io
from datetime import datetime, timedelta
from collections import Counter
import re

# 1. 페이지 설정
st.set_page_config(page_title="유튜브 수익화 마스터 v6.1", layout="wide")

# 2. 모든 프로젝트 테마 (누락 없이 전체 복구)
THEMES = {
    "👴 시니어/경제/심리학/썰": ["노후 준비", "60대 재테크", "노후 심리학", "실화 썰", "부모님 건강"],
    "⚔️ 무협/웹툰/스토리": ["무협지 리뷰", "먼치킨 애니 요약", "웹툰 추천", "무협지 세계관"],
    "🇯🇵 일본/지브리/BGM": ["Ghibli lofi", "일본 로드뷰 감성", "공부할 때 듣는 음악", "애니메이션 BGM"],
    "💃 K-pop/아이돌/SIA": ["SIA 아이돌", "Kpop idol AI", "신인 아이돌 분석", "아이돌 챌린지"],
    "🇰🇷 국뽕/해외반응": ["한국 자부심", "해외 반응 경악", "외국인 한국 음식", "한국 기술력"]
}

# 3. 데이터 전략 가이드 (좋아요 % 설명 포함)
with st.expander("📖 💡 수익화 전략 가이드 (벤치마킹 필수 수치)", expanded=True):
    c_g1, c_g2 = st.columns(2)
    with c_g1:
        st.markdown("### 💎 바이럴 아웃라이어 (Outlier)")
        st.info("바이럴 점수 **5.0배 이상**은 채널 규모를 이겨낸 '천기누설' 영상입니다. 제목/썸네일 구도를 그대로 벤치마킹하세요!")
    with c_g2:
        st.markdown("### ❤️ 좋아요 % (시청자 만족도)")
        st.markdown("""
        - **1.0% 미만:** 낚시성 영상 주의
        - **2.0% ~ 4.0%:** 건강한 알고리즘 유입
        - **5.0% 이상:** 찐팬들의 열광. 댓글 질문에서 다음 영상 주제를 찾으세요.
        """)
    st.warning("💡 **팁:** 시니어 및 아이돌 프로젝트는 매일 **'최근 1일'** 데이터를 확인하는 것이 수익화의 핵심입니다!")

st.title("🛡️ 유튜브 수익화 올인원 분석 마스터")
st.markdown("---")

# 4. 사이드바 설정
with st.sidebar:
    st.header("⚙️ 검색 전략 설정")
    user_api_key = st.text_input("YouTube API Key", type="password")
    
    selected_theme = st.selectbox("진행 중인 프로젝트 테마", ["직접 입력"] + list(THEMES.keys()))
    keyword = st.text_input("검색 키워드", value=THEMES[selected_theme][0] if selected_theme != "직접 입력" else "")
    
    c_s1, c_s2 = st.columns(2)
    with c_s1: date_range = st.selectbox("업로드 기간", ["최근 7일", "최근 1일", "최근 30일"])
    with c_s2: v_format = st.selectbox("영상 포맷", ["전체", "롱폼", "숏폼"])
    
    st.markdown("---")
    st.subheader("🧪 필터링 (0% 시 전체 노출)")
    min_like_ratio = st.slider("최소 좋아요 (%)", 0.0, 10.0, 0.0)
    max_results = st.slider("검색 요청 개수", 10, 100, 30)
    
    search_button = st.button("🚀 수익화 분석 엔진 가동")

# 5. 데이터 엔진
if search_button:
    if not user_api_key or not keyword:
        st.error("⚠️ API 키와 키워드를 입력해주세요.")
    else:
        try:
            youtube = build('youtube', 'v3', developerKey=user_api_key)
            p_after = (datetime.utcnow() - timedelta(days=7 if "7" in date_range else 1 if "1" in date_range else 30)).isoformat() + "Z"

            search_request = youtube.search().list(
                q=keyword, part='snippet', maxResults=max_results, type='video',
                publishedAfter=p_after, order='relevance'
            ).execute()

            video_data = []
            all_titles = ""

            with st.spinner('황금 데이터를 분석 중입니다...'):
                for idx, item in enumerate(search_request['items'], 1):
                    v_id = item['id']['videoId']
                    snip = item['snippet']
                    
                    v_res = youtube.videos().list(part='statistics,contentDetails', id=v_id).execute()['items'][0]
                    v_stats = v_res['statistics']
                    v_dur = v_res['contentDetails']['duration']
                    
                    is_shorts = 'M' not in v_dur and 'H' not in v_dur
                    if v_format == "롱폼" and is_shorts: continue
                    if v_format == "숏폼" and not is_shorts: continue

                    c_stats = youtube.channels().list(part='statistics', id=snip['channelId']).execute()['items'][0]['statistics']
                    v_count = int(v_stats.get('viewCount', 0))
                    s_count = int(c_stats.get('subscriberCount', 1))
                    l_count = int(v_stats.get('likeCount', 0))
                    
                    v_per_s = round((v_count / s_count * 100), 1)
                    l_per_v = round((l_count / v_count * 100), 1) if v_count > 0 else 0
                    o_score = round(v_per_s / 100, 1)

                    val_j = "보통"
                    if o_score >= 5.0: val_j = "💎 대박 (필수분석)"
                    elif o_score >= 3.0: val_j = "⭐ 우수"

                    if l_per_v >= min_like_ratio:
                        all_titles += " " + snip['title']
                        video_data.append({
                            '순번': idx, '이미지': snip['thumbnails']['default']['url'], '포맷': "숏폼" if is_shorts else "롱폼",
                            '채널명': snip['channelTitle'], '동영상제목': snip['title'], '업로드날짜': snip['publishedAt'][:10],
                            '구독자수': s_count, '조회수': v_count, '좋아요수': l_count, '댓글수': int(v_stats.get('commentCount', 0)),
                            '구독자대비조회수(%)': v_per_s, '좋아요(%)': l_per_v, '바이럴점수': o_score, '가치판단': val_j,
                            '링크': f"https://youtu.be/{v_id}"
                        })

            df = pd.DataFrame(video_data)
            if not df.empty:
                df = df.sort_values(by='바이럴점수', ascending=False)
                df['순번'] = range(1, len(df) + 1)

                # --- 신규: 대박(Diamond) 하이라이트 섹션 ---
                daebak_df = df[df['바이럴점수'] >= 5.0]
                if not daebak_df.empty:
                    st.subheader("🏆 오늘의 벤치마킹 1순위 (💎 대박 영상)")
                    st.data_editor(daebak_df, column_config={"이미지": st.column_config.ImageColumn(), "링크": st.column_config.LinkColumn()}, hide_index=True, use_container_width=True)
                    st.markdown("---")

                # 하단 전체 결과 및 키워드
                col1, col2 = st.columns([2, 1])
                with col1:
                    st.subheader(f"📋 전체 분석 결과 ({len(df)}개)")
                    st.data_editor(df, column_config={"이미지": st.column_config.ImageColumn(), "링크": st.column_config.LinkColumn()}, hide_index=True, use_container_width=True)
                
                with col2:
                    st.subheader("📊 썸네일 핵심 키워드")
                    words = re.findall(r'[가-힣a-zA-Z]{2,}', all_titles)
                    word_df = pd.DataFrame(Counter(words).most_common(12), columns=['키워드', '빈도수'])
                    st.bar_chart(word_df.set_index('키워드'))
                    st.table(word_df)

                st.download_button("📥 전체 분석 데이터 다운로드", df.to_csv(index=False).encode('utf-8-sig'), f"{keyword}_master.csv")
            else:
                st.warning("조건에 맞는 영상이 없습니다.")

        except Exception as e:
            st.error(f"오류: {e}")
