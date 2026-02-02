import streamlit as st
import pandas as pd
from googleapiclient.discovery import build
import io
from datetime import datetime, timedelta

# 페이지 설정
st.set_page_config(page_title="글로벌 유튜브 트렌드 분석기", layout="wide")

# --- 추천 테마 (사용자 프로젝트 맞춤형) ---
THEMES = {
    "👴 시니어/경제/심리": ["60대 재테크", "노후 심리학", "부자들의 습관", "시니어 일자리"],
    "🇯🇵 일본/지브리 감성": ["日本の風景 lofi", "ジブリ風 BGM", "일본 브이로그", "Tokyo Street View"],
    "💃 K-pop/아이돌/SIA": ["Kpop idol AI", "SIA 아이돌", "NewJeans style", "아이돌 챌린지 트렌드"]
}

# --- 상단 벤치마킹 가이드 ---
with st.expander("📖 💡 글로벌 벤치마킹 필승 전략", expanded=True):
    st.markdown("""
    ### 🎯 외국 채널 분석 시 주의깊게 볼 것
    1. **언어 장벽을 넘는 썸네일:** 글자가 없어도 이해되는 썸네일인가? 어떤 색감을 썼는가? (사용자님의 **지브리/웹툰 스타일** 적용 포인트 찾기)
    2. **글로벌 조회수 폭발 지점:** 특정 국가에 국한되지 않고 전 세계인이 공감하는 주제인가? (예: 경제적 자유, 휴식용 BGM 등)
    3. **구독자 대비 조회수(%)**: 외국 채널이라도 **300%**가 넘는다면 그 나라 알고리즘의 선택을 받은 '치트키'가 숨어있다는 뜻입니다.
    """)

st.title("🌎 글로벌 유튜브 실시간 분석 도구")
st.markdown("---")

# --- 사이드바 설정 ---
with st.sidebar:
    st.header("⚙️ 검색 설정")
    user_api_key = st.text_input("YouTube API Key", type="password")
    
    selected_theme = st.selectbox("진행 중인 프로젝트 테마", ["직접 입력"] + list(THEMES.keys()))
    keyword = st.text_input("검색 키워드 (한글, 영어, 일본어 모두 가능)", value=THEMES[selected_theme][0] if selected_theme != "직접 입력" else "")
    
    date_range = st.selectbox("업로드 기간", ["최근 7일", "최근 1일", "최근 30일", "전체"])
    
    st.markdown("---")
    st.subheader("🧪 필터링 및 노출")
    min_like_ratio = st.slider("최소 반응도(좋아요) (%)", 0.0, 10.0, 2.0)
    max_results = st.slider("추출 개수", 1, 50, 20)
    
    search_button = st.button("🔍 글로벌 데이터 분석 시작")

# --- 데이터 추출 로직 ---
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
            with st.spinner('전 세계 데이터를 분석 중입니다...'):
                for item in search_request['items']:
                    v_id = item['id']['videoId']
                    snippet = item['snippet']
                    v_stats = youtube.videos().list(part='statistics', id=v_id).execute()['items'][0]['statistics']
                    c_stats = youtube.channels().list(part='statistics', id=snippet['channelId']).execute()['items'][0]['statistics']

                    v_count = int(v_stats.get('viewCount', 0))
                    s_count = int(c_stats.get('subscriberCount', 0))
                    l_count = int(v_stats.get('likeCount', 0))
                    
                    v_per_s = round((v_count / s_count * 100), 1) if s_count > 0 else 0
                    l_per_v = round((l_count / v_count * 100), 1) if v_count > 0 else 0

                    if l_per_v >= min_like_ratio:
                        video_data.append({
                            '썸네일': snippet['thumbnails']['default']['url'],
                            '채널명': snippet['channelTitle'],
                            '동영상제목': snippet['title'],
                            '업로드': snippet['publishedAt'][:10],
                            '조회수': v_count,
                            '구독자': s_count,
                            '구독자대비조회수(%)': v_per_s,
                            '좋아요(%)': l_per_v,
                            '링크': f"https://youtu.be/{v_id}"
                        })

            df = pd.DataFrame(video_data)
            if not df.empty:
                df = df.sort_values(by='구독자대비조회수(%)', ascending=False)
                st.success(f"✅ '{keyword}' 검색 결과 {len(df)}건을 분석했습니다.")
                
                # 썸네일 이미지를 화면에 표시하기 위한 설정
                st.data_editor(
                    df,
                    column_config={
                        "썸네일": st.column_config.ImageColumn("이미지", help="영상 썸네일 미리보기"),
                        "링크": st.column_config.LinkColumn("링크")
                    },
                    hide_index=True,
                    use_container_width=True
                )

                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df.to_excel(writer, index=False)
                st.download_button("📥 전체 데이터 엑셀 다운로드", output.getvalue(), f"global_{keyword}_stats.xlsx")
            else:
                st.warning("조건에 맞는 영상이 없습니다.")

        except Exception as e:
            st.error(f"오류 발생: {e}")
