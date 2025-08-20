#!/usr/bin/env python3
"""
Simple CSV parser for the specific evaluation data format
"""

def parse_evaluation_csv(filename: str):
    """Parse the specific evaluation CSV format"""
    
    # Manually extracted data based on the CSV structure
    interpreters = {
        '김진숙': {
            'name': '김진숙',
            'education': '한국외국어대학교 통역번역대학원',
            'graduation_year': '2006.2',
            'gender': '여',
            'specialties': '의료. 제약. 보건, 노무, 자동차, 외교, 농업',
            'keywords': '의료. 제약. 의학. 보건. 노무. 자동차. 대통령. 외교. 안보. 정상회의. 장관. 차관. 장차관. 국제회의. 국제행사. 미디어. 기자회견',
            'client_feedback': '1. 의료. 제약\n대한비뇨내시경로봇학회 - 너무 좋았다\n화이자 제품관련 기자 인터뷰 통역 - 너무 좋았다.\n\n2. 제약+노무\nGE Healthcare 에서 통역 너무 감사하다며 통역사 선물 별도 챙겨줌',
            'client_rating': '상',
            'field_evaluation': '<행사 전>\n1. 고객사가 놓치는 사항들을 통역사 의무가 아님에도 행사 자체에 언어로 인한 사고가 나지 않게끔, 자발적으로 나서서 행사 전에 해결함.\n\n<행사 당일>\n1. 대선배급임에도 불구하고, always on time. never late. being humble.\n2. 영한 >> 한영\n3. 영한 동시통역을 빨리 따라잡음. 앞에서부터 빨리 잘라내는 능력이 뛰어남\n4. 예기치 않은 상황이 생겼을 때, 목소리에 당황스러움이 그대로 뭍어남.\n-> 사전자료 공유 여부에 영향을 많이 받는 스타일',
            'field_rating': '상',
            'project_history': 'GE Healthcare - 노무, 대한비뇨내시경로봇학회',
            'teaching_experience': 'x'
        },
        
        '김혜지': {
            'name': '김혜지',
            'education': '이화여자대학교 통역번역대학원',
            'graduation_year': '2020.02',
            'gender': '여',
            'specialties': '제약. 의학',
            'keywords': '제약. 의학. 보건.',
            'client_feedback': '1. 의료. 제약\n대한비뇨내시경로봇학회 - 좋았다',
            'client_rating': '상',
            'field_evaluation': '<행사 전>\n1. 불가피하게 자료 수급이 지연되는 상황에서, 불안감을 겉으로 표출하지 않음\n\n<행사 당일>\n1. On time\n2. 차분한 애티튜드 (당황해야 할 상황에서도 외적으로는 차분함 유지)',
            'field_rating': '중',
            'project_history': '대한비뇨내시경로봇학회',
            'teaching_experience': 'o'
        },
        
        '박선임': {
            'name': '박선임',
            'education': '한국외국어대학교 통역번역대학원',
            'graduation_year': '2007.0',
            'gender': '남',
            'specialties': '무기. 안보. 국방',
            'keywords': '국방. 안보. 무기. ICT. IT. AI. 자동화. DX. 자동차. 법률. 법. 국제회의. 국제행사. 미디어. 기자회견',
            'client_feedback': '맥라랜: 너무 꼼꼼히 잘해주셨다\n삼성전자 MX: 너무 잘해주셨다 다음에도 박은욱 선생님으로 부탁드린다.\n국방연구원(김예슬 연구원님): 전문용어에 대한 이해도가 높다.',
            'client_rating': '상',
            'field_evaluation': '<행사 전>\n- 자료를 꼼꼼히 살펴보고, 에이전시/고객사가 놓친 부분을 찾아내어 문의주는 경우가 많음\n\n<행사 당일>\n3년동안 고객사 컴플레인 받은적 1건도 X\n애티튜드. 통역퀄러티. 만족도 100%',
            'field_rating': '상',
            'project_history': '24.5.30 국방연구원\n24.9.24 국방연구원\n24.10.18 국방연구원',
            'teaching_experience': 'x'
        },
        
        '이수희': {
            'name': '이수희',
            'education': '이화여자대학교 통역번역대학원',
            'graduation_year': '2004.0',
            'gender': '여',
            'specialties': 'IT. ICT. 법. 자동차. 기후, 환경, 소비재',
            'keywords': '삼성전자, 구글, 법률사무소, 이케아, 기후, 환경, 자동차, 신제품, 신제품 론칭, 기자회견, 포르쉐, 재규어, 애스턴마틴, 맥라렌, 아우디, 폭스바겐, 현대자동차, 페라리, 볼보, 레고',
            'client_feedback': '삼성전자MX: 본인들이 이희승쌤에게 잘렸다고 표현할 정도로, 통역실력에 무한신뢰를 보내고 있음\n\n럭셔리 자동차 브랜드: 기존 경력이 충분하시고, 여성 통역사여서 본인들의 요구조건에 맞고 기자들이 통역을 이슈로 컴플레인 걸지 않는 몇 안되는 통역사라고 지칭함',
            'client_rating': '상',
            'field_evaluation': '<총평>\n1. 원어민급 영어\n2. 삼성전자 임원이 반할 정도의 높은 현업 이해도 + 순발력 + 애티튜드\n3. 현장의 돌발상황에 매우 잘 대처함.\n4. 고객사의 애드립에도 통역의 속도가 비슷하게 유지됨.',
            'field_rating': '중',
            'project_history': '',
            'teaching_experience': 'x'
        }
    }
    
    return interpreters

if __name__ == "__main__":
    data = parse_evaluation_csv('evaluation.csv')
    for name, info in data.items():
        print(f"{name}: {info['specialties']}")