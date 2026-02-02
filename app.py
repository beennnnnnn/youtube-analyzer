import streamlit as st
import pandas as pd
from googleapiclient.discovery import build
import io

# 1. 페이지 설정 (맥 앱 느낌의 다크/라이트 모드 지원)
st.set_page_config(page_title="유튜브 키워드 분석기", layout="wide")

st.title("📺 유튜브 데이터 추출 및 엑셀 변환기")
st.markdown("---")

# 2. 사이드바 - 사용자 입력창
with st.sidebar:
    st.header("⚙️ 설정")
    user_api_key = st.text_input("YouTube API Key를 입력하세요", type="password", help="Google Cloud Console에서 발급받은 키를 넣어주세요.")
    keyword = st.text_input("검색할 키워드", placeholder="예: 캠핑 장비")
    max_results = st.slider("추출 개수", 1, 50, 20)
    
    st.markdown("---")
    search_button = st.button("🚀 데이터 추출 시작")

# 3. 데이터 추출 로직
if search_button:
    if not user_api_key or not keyword:
        st.error("⚠️ API 키와 키워드를 모두 입력해야 합니다.")
    else:
        try:
            youtube = build('youtube', 'v3', developerKey=user_api_key)
            
            # 검색 실행
            search_request = youtube.search().list(
                q=keyword, part='snippet', maxResults=max_results, type='video'
            ).execute()

            video_data = []

            with st.spinner('데이터 수집 중... 잠시만 기다려주세요.'):
                for idx, item in enumerate(search_request['items'], 1):
                    v_id = item['id']['videoId']
                    c_id = item['snippet']['channelId']

                    # 영상 및 채널 통계 가져오기
                    v_stats = youtube.videos().list(part='statistics', id=v_id).execute()['items'][0]['statistics']
                    c_stats = youtube.channels().list(part='statistics', id=c_id).execute()['items'][0]['statistics']

                    view_count = int(v_stats.get('viewCount', 0))
                    sub_count = int(c_stats.get('subscriberCount', 0))
                    like_count = int(v_stats.get('likeCount', 0))

                    video_data.append({
                        '순번': idx,
                        '채널명': item['snippet']['channelTitle'],
                        '동영상제목': item['snippet']['title'],
                        '업로드 날짜': item['snippet']['publishedAt'][:10],
                        '구독자 수': sub_count,
                        '조회수': view_count,
                        '구독자대비조회수(%)': round((view_count / sub_count * 100), 2) if sub_count > 0 else 0,
                        '조회수 대비 좋아요(%)': round((like_count / view_count * 100), 2) if view_count > 0 else 0,
                        '좋아요 수': like_count,
                        '댓글수': v_stats.get('commentCount', 0),
                        '평균시청시간': '비공개(본인만 가능)',
                        '노출 수': '비공개(본인만 가능)',
                        '클릭률': '비공개(본인만 가능)',
                        '단축링크': f"https://youtu.be/{v_id}"
                    })

            # 데이터프레임 생성
            df = pd.DataFrame(video_data)

            # 결과 화면 출력
            st.success(f"✅ '{keyword}'에 대한 데이터 {len(df)}건을 수집했습니다.")
            st.dataframe(df, use_container_width=True)

            # 4. 엑셀 다운로드 버튼
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                df.to_excel(writer, index=False, sheet_name='YouTube_Stats')
            
            st.download_button(
                label="📥 엑셀 파일로 다운로드",
                data=output.getvalue(),
                file_name=f"youtube_{keyword}_stats.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        except Exception as e:
            st.error(f"에러 발생: API 키가 잘못되었거나 할당량이 초과되었습니다. ({e})")