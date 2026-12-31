"""매일 Shorts 2종 자동 제작: 단어 찾기(8x8 고난도) 1개 + 블록 세기 1개

사용법: python3 daily_shorts.py [YYYYMMDD]
 - 안 쓴 주제를 THEMES 순서대로 골라 쓰고 daily_used.json 에 기록 (중복 방지)
 - 결과: out/daily/<날짜>/word.mp4, block.mp4, info.json
 - 남은 주제가 5개 미만이면 경고 → THEMES 에 새 주제 추가할 것
"""
import json, os, random, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
from ws_shorts import render as ws_render
from cube_count import render as cube_render, make_heights

# 이미 쓴 주제(수동 제작분): 탈것 새 곤충 떡 산 김치 가전제품 운동 전통차 색깔 직업 악기 날씨 반찬 명절 과일 채소 꽃
THEMES = [
    ("동물", "호랑이,코끼리,기린,원숭이,사자,토끼,여우,다람쥐"),
    ("바다 먹거리", "고등어,오징어,문어,새우,꽃게,조개,멸치,갈치"),
    ("나라", "한국,미국,일본,중국,영국,독일,프랑스,호주"),
    ("도시", "서울,부산,대구,인천,광주,대전,울산,제주"),
    ("가구", "침대,소파,식탁,의자,책상,옷장,서랍장,장롱"),
    ("한식", "비빔밥,불고기,김밥,떡볶이,잡채,냉면,삼계탕,된장찌개"),
    ("신체 부위", "머리,어깨,무릎,발가락,손가락,눈썹,팔꿈치,허리"),
    ("옷", "바지,치마,셔츠,조끼,외투,양말,모자,장갑"),
    ("곡식", "보리,현미,찹쌀,옥수수,귀리,녹두,메밀,기장"),
    ("하늘과 날씨", "무지개,구름,바람,번개,안개,이슬,노을,소나기"),
    ("학용품", "연필,지우개,공책,필통,가위,색종이,크레파스,볼펜"),
    ("옛날 놀이", "윷놀이,제기차기,팽이치기,연날리기,술래잡기,딱지치기,고무줄,공기놀이"),
    ("집 안 공간", "거실,안방,부엌,화장실,현관,베란다,다락방,마당"),
    ("옛날 살림살이", "항아리,가마솥,맷돌,절구,부채,한복,버선,장독대"),
    ("병원 단어", "의사,간호사,주사,약국,체온계,붕대,청진기,구급차"),
    ("주방 도구", "냄비,프라이팬,국자,주걱,도마,뒤집개,수저,밥그릇"),
    ("겨울 풍경", "목도리,장갑,난로,눈사람,썰매,호빵,군고구마,붕어빵"),
    ("시장 먹거리", "순대,어묵,호떡,김말이,튀김,족발,빈대떡,만두"),
    ("산나물", "고사리,도라지,더덕,취나물,냉이,달래,미나리,두릅"),
    ("몸에 좋은 약재", "인삼,홍삼,대추,생강,감초,구기자,오미자,당귀"),
    ("집안일", "빨래,설거지,청소,다림질,요리,장보기,걸레질,분리수거"),
    ("전통 간식", "약과,유과,강정,다식,약식,곶감,누룽지,식혜"),
    ("바다 풍경", "등대,갈매기,파도,모래,갯벌,해녀,돛단배,수평선"),
    ("새해 인사", "덕담,세배,떡국,복주머니,해돋이,윷놀이,연날리기,세뱃돈"),
    ("농촌 풍경", "허수아비,경운기,논두렁,원두막,초가집,우물,외양간,모내기"),
    ("좋은 말", "감사,축하,사랑,건강,행복,웃음,희망,용기"),
    ("우리나라 명소", "경복궁,창덕궁,남산,불국사,첨성대,석굴암,한라산,설악산"),
    ("민물고기", "붕어,잉어,메기,미꾸라지,송사리,빙어,쏘가리,피라미"),
    ("목욕탕 풍경", "때수건,바가지,비누,세숫대야,샴푸,냉탕,온탕,사우나"),
    ("옛날 가게", "방앗간,구멍가게,이발소,양복점,사진관,다방,복덕방,솜틀집"),
    ("견과류", "호두,땅콩,은행,아몬드,도토리,호박씨,캐슈너트,해바라기씨"),
    ("나무 이름", "소나무,은행나무,단풍나무,버드나무,감나무,대나무,느티나무,벚나무"),
]
CUBE_LEVELS = [(3, 3, 15), (4, 3, 15), (4, 4, 15), (5, 3, 20), (4, 3, 15), (5, 4, 20)]  # (바닥, 최대높이, 시간)
USED = os.path.join(HERE, "daily_used.json")


def main(day):
    log = json.load(open(USED)) if os.path.exists(USED) else []
    if any(e["date"] == day for e in log):
        print("이미 만든 날짜:", day); return
    used = {e["theme"] for e in log}
    left = [t for t in THEMES if t[0] not in used]
    if not left:
        sys.exit("주제가 다 떨어졌어요 – THEMES 에 새 주제를 추가하세요")
    theme, words = left[0]
    k = len(log)
    out = f"out/daily/{day}"; os.makedirs(out, exist_ok=True)
    ws_render(theme, words.split(","), f"{out}/_ws", 8, seed=500 + k, find=35,
              bgm=["pluck", "musicbox"][k % 2], hard=True)
    os.replace(f"{out}/_ws/shorts.mp4", f"{out}/word.mp4")
    n, mx, find = CUBE_LEVELS[k % len(CUBE_LEVELS)]
    seed = 700 + k
    ans = int(make_heights(n, mx, random.Random(seed)).sum())
    cube_render(f"{out}/block.mp4", seed=seed, n=n, find=find, mx=mx)
    info = {"date": day, "theme": theme, "words": words.split(","), "cube": {"seed": seed, "base": n, "max": mx, "answer": ans}}
    json.dump(info, open(f"{out}/info.json", "w"), ensure_ascii=False, indent=1)
    log.append(info); json.dump(log, open(USED, "w"), ensure_ascii=False, indent=1)
    print("INFO", json.dumps(info, ensure_ascii=False))
    if len(left) - 1 < 5:
        print(f"경고: 남은 단어 주제 {len(left)-1}개 – THEMES 에 새 주제를 추가하세요")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else
         datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y%m%d"))
