import streamlit as st
import pandas as pd
from googleapiclient.discovery import build
import io
from datetime import datetime, timedelta
from collections import Counter
import re

# 페이지 설정 및 테마 적용
st.set_page_config(page_title="유튜브 수익화 마스터 v5.0", layout="wide")

# --- 1. 글로벌 추천 테마 ---
THEMES = {
    "👴 시니어/썰/국뽕": ["노후 준비", "소름 돋는 실화 썰", "한국 자부심 국뽕", "60대 재테크"],
    "⚔️ 무협/웹툰/스토리": ["무협지 리뷰", "먼치킨 애니 요약", "웹툰 추천", "무협 세계관"],
    "🎵 감성 BGM/지브리": ["Ghibli lofi", "일본 로드뷰 감성", "공부할 때 듣는 음악", "애니메이션 BGM"],
    "💃 K-pop/아이돌/SIA": ["SIA 아이돌", "Kpop idol AI", "아이돌 챌린지 트렌드", "신인 아이돌 분석"]
}

# --- 2. 통합 벤치마킹 전략 가이드 ---
with st.expander("📖 💡 수익화 마스터 클래스: 바이럴 영상 찾는 법", expanded=True):
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown("### 🚀 바이럴 아웃라이어(Viral Outlier)")
        st.info("구독자 수 대비 조회수가 **500% 이상**인 영상을 주목하세요. 채널의 체급을 무시하고 알고리즘이 폭발시킨 '황금 공식'이 들어있습니다.")
    with col_g2:
        st.markdown("### 📱 포맷별 공략")
        st.success("**숏폼(Shorts)**은 시청각적 자극과 챌린지 위주로, **롱폼**은 깊이 있는 스토리텔링(썰/무협) 위주로 분석하세요.")
    
    st.markdown("---")
    st.markdown("""
    | 수치 | 분석 가치 | 벤치마킹 포인트 |
    | :--- | :--- | :--- |
    | **반응도 5%↑** | ⭐⭐⭐⭐⭐ | 찐팬들이 열광함. **첫 30초 도입부** 무조건 필사할 것! |
    | **아웃라이어 점수↑** | ⭐⭐⭐⭐⭐ | 소형 채널이 대형 채널을 이긴 비결(제목/썸네일) 분석. |
    """)

st.title("🛡️ 유튜브 수익화 마스터 엔진")
st.markdown("---")

# --- 3. 사이드바: 고급 전략 설정 ---
with st.sidebar:
    st.header("⚙️ 검색 및 AI 필터")
    user_api_key = st.text_input("YouTube API Key", type="password")
    
    selected_theme = st.selectbox("프로젝트 테마", ["직접 입력"] + list(THEMES.keys()))
    keyword = st.text_input("검색 키워드", value=THEMES[selected_theme][0] if selected_theme != "직접 입력" else "")
    
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        date_range = st.selectbox("기간", ["최근 7일", "최근 1일", "최근 30일"])
    with col_s2:
        v_format = st.selectbox("포맷", ["전체", "롱폼", "숏폼(Shorts)"])
    
    st.markdown("---")
    st.subheader("🧪 전략적 임계값")
    min_like_ratio = st.slider("최소 반응도(좋아요 %)", 0.0, 10.0, 2.0)
    max_results = st.slider("분석 데이터 양", 20, 100, 50)
    
    search_button = st.button("🚀 수익화 엔진 가동")

# --- 4. 엔진 로직 ---
if search_button:
    if not user_api_key or not keyword:
        st.error("⚠️ 설정이 부족합니다.")
    else:
        try:
            youtube = build('youtube', 'v3', developerKey=user_api_key)
            
            # 날짜 설정
            p_after = (datetime.utcnow() - timedelta(days=7 if "7" in date_range else 1 if "1" in date_range else 30)).isoformat() + "Z"

            search_request = youtube.search().list(
                q=keyword, part='snippet', maxResults=max_results, type='video',
                publishedAfter=p_after, order='relevance'
            ).execute()

            video_data = []
            all_titles = ""

            with st.spinner('알고리즘 사냥 중...'):
                for item in search_request['items']:
                    v_id = item['id']['videoId']
                    snip = item['snippet']
                    
                    # 상세 데이터 수집 (포맷 확인용 contentDetails 추가)
                    v_res = youtube.videos().list(part='statistics,contentDetails', id=v_id).execute()['items'][0]
                    v_stats = v_res['statistics']
                    v_duration = v_res['contentDetails']['duration'] # 예: PT15M33S
                    
                    # 숏폼 판별 (1분 미만)
                    is_shorts = 'M' not in v_duration and 'H' not in v_duration
                    if v_format == "롱폼" and is_shorts: continue
                    if v_format == "숏폼(Shorts)" and not is_shorts: continue

                    c_stats = youtube.channels().list(part='statistics', id=snip['channelId']).execute()['items'][0]['statistics']

                    v_count = int(v_stats.get('viewCount', 0))
                    s_count = int(c_stats.get('subscriberCount', 1))
                    l_count = int(v_stats.get('likeCount', 0))
                    
                    v_per_s = round((v_count / s_count * 100), 1)
                    l_per_v = round((l_count / v_count * 100), 1) if v_count > 0 else 0
                    
                    # 아웃라이어 점수 (구독자 대비 조회수 가중치)
                    outlier_score = round(v_per_s / 100, 1)

                    if l_per_v >= min_like_ratio:
                        all_titles += " " + snip['title']
                        video_data.append({
                            '이미지': snip['thumbnails']['default']['url'],
                            '포맷': "숏폼" if is_shorts else "롱폼",
                            '제목': snip['title'],
                            '조회수': v_count,
                            '구독자대비조회수(%)': v_per_s,
                            '바이럴점수': outlier_score,
                            '좋아요(%)': l_per_v,
                            '채널명': snip['channelTitle'],
                            '링크': f"https://youtu.be/{v_id}"
                        })

            df = pd.DataFrame(video_data)
            
            if not df.empty:
                df = df.sort_values(by='바이럴점수', ascending=False)

                # --- 5. AI 전략 대시보드 ---
                st.subheader("🤖 AI 전략 리포트")
                words = re.findall(r'[가-힣a-zA-Z]{2,}', all_titles)
                top_words = [w for w, c in Counter(words).most_common(5)]
                
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.metric("최고 바이럴 점수", f"{df['바이럴점수'].max()}x")
                with c2:
                    st.metric("핵심 키워드", top_words[0] if top_words else "-")
                with c3:
                    st.write("**추천 제목 조합:**")
                    st.code(f"[{top_words[0] if len(top_words)>0 else ''}] 때문에 {top_words[1] if len(top_words)>1 else ''}한 사연 (경악)")

                # 결과 테이블
                st.subheader("🔍 벤치마킹 상세 데이터")
                st.data_editor(df, column_config={
                    "이미지": st.column_config.ImageColumn(),
                    "링크": st.column_config.LinkColumn(),
                    "바이럴점수": st.column_config.NumberColumn(format="%.1f x", help="구독자 수 대비 몇 배의 조회수를 기록했는지 나타냅니다.")
                }, hide_index=True, use_container_width=True)

                st.download_button("📥 최종 분석 보고서 다운로드", df.to_csv(index=False).encode('utf-8-sig'), f"{keyword}_master_report.csv")
            else:
                st.warning("조건에 부합하는 바이럴 영상이 없습니다.")

        except Exception as e:
            st.error(f"오류: {e} (API 권한 및 할당량을 확인하세요)")
