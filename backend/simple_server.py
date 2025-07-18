#!/usr/bin/env python3
"""
Simplified version of the credit card application chatbot
Running without external dependencies
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from datetime import datetime
from enum import Enum
from typing import Dict, Optional, List, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConversationState(str, Enum):
    GREETING = "greeting"
    NAME = "name"
    RESIDENCE = "residence"
    EMPLOYMENT = "employment"
    INCOME = "income"
    CREDIT_CHECK = "credit_check"
    CARD_OPTIONS = "card_options"
    ADDITIONAL_INFO = "additional_info"
    CONFIRMATION = "confirmation"
    COMPLETED = "completed"

sessions = {}

CARD_OPTIONS = [
    {
        "name": "삼성카드 taptap O",
        "annual_fee": "없음",
        "benefits": ["온라인 쇼핑 2% 적립", "대중교통 1% 적립", "편의점 1% 적립"],
        "min_income": 0,
        "recommended_for": ["온라인 쇼핑", "대중교통 이용자"]
    },
    {
        "name": "신한카드 Deep Dream",
        "annual_fee": "15,000원",
        "benefits": ["전 가맹점 1.5% 적립", "주유 3% 할인", "커피 50% 할인"],
        "min_income": 3000000,
        "recommended_for": ["차량 소유자", "커피 애호가"]
    }
]

class ChatbotHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>신용카드 신청 챗봇</title>
                <style>
                    body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
                    #chat { border: 1px solid #ccc; height: 400px; overflow-y: auto; padding: 10px; margin-bottom: 10px; }
                    .message { margin: 10px 0; padding: 10px; border-radius: 5px; }
                    .user { background-color: #e3f2fd; text-align: right; }
                    .assistant { background-color: #f5f5f5; }
                    .options { margin-top: 10px; }
                    .option-btn { margin: 5px; padding: 5px 10px; cursor: pointer; }
                    input { width: 70%; padding: 10px; }
                    button { padding: 10px 20px; }
                </style>
            </head>
            <body>
                <h1>신용카드 신청 AI 챗봇</h1>
                <div id="chat"></div>
                <div>
                    <input type="text" id="message" placeholder="메시지를 입력하세요...">
                    <button onclick="sendMessage()">전송</button>
                </div>
                <script>
                    let sessionId = 'session_' + Date.now();
                    let currentState = 'greeting';
                    
                    function addMessage(role, content, options) {
                        const chat = document.getElementById('chat');
                        const msgDiv = document.createElement('div');
                        msgDiv.className = 'message ' + role;
                        msgDiv.innerHTML = content;
                        
                        if (options && options.length > 0) {
                            const optDiv = document.createElement('div');
                            optDiv.className = 'options';
                            options.forEach(opt => {
                                const btn = document.createElement('button');
                                btn.className = 'option-btn';
                                btn.textContent = opt;
                                btn.onclick = () => {
                                    document.getElementById('message').value = opt;
                                    sendMessage();
                                };
                                optDiv.appendChild(btn);
                            });
                            msgDiv.appendChild(optDiv);
                        }
                        
                        chat.appendChild(msgDiv);
                        chat.scrollTop = chat.scrollHeight;
                    }
                    
                    async function sendMessage() {
                        const input = document.getElementById('message');
                        const message = input.value.trim();
                        if (!message && currentState !== 'greeting') return;
                        
                        if (message) {
                            addMessage('user', message);
                            input.value = '';
                        }
                        
                        try {
                            const response = await fetch('/chat', {
                                method: 'POST',
                                headers: {'Content-Type': 'application/json'},
                                body: JSON.stringify({
                                    message: message,
                                    session_id: sessionId,
                                    current_state: currentState
                                })
                            });
                            
                            const data = await response.json();
                            addMessage('assistant', data.message, data.options);
                            currentState = data.next_state;
                            
                            if (data.card_recommendations) {
                                let cardsHtml = '<h4>추천 카드:</h4>';
                                data.card_recommendations.forEach(card => {
                                    cardsHtml += '<div style="border: 1px solid #ddd; padding: 10px; margin: 5px 0;">';
                                    cardsHtml += '<strong>' + card.name + '</strong><br>';
                                    cardsHtml += '연회비: ' + card.annual_fee + '<br>';
                                    cardsHtml += '혜택: ' + card.benefits.join(', ') + '<br>';
                                    cardsHtml += '</div>';
                                });
                                addMessage('assistant', cardsHtml);
                            }
                        } catch (error) {
                            addMessage('assistant', '오류가 발생했습니다: ' + error.message);
                        }
                    }
                    
                    // 초기 메시지
                    sendMessage();
                </script>
            </body>
            </html>
            """
            self.wfile.write(html.encode())

    def do_POST(self):
        if self.path == '/chat':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            session_id = data.get('session_id')
            message = data.get('message', '')
            current_state = data.get('current_state', 'greeting')
            
            # Initialize session
            if session_id not in sessions:
                sessions[session_id] = {}
            
            session_data = sessions[session_id]
            
            # Generate response based on state
            response = self.generate_response(current_state, session_data, message)
            
            # Send response
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

    def generate_response(self, state, session_data, user_message):
        if state == 'greeting':
            return {
                "message": "안녕하세요! 신용카드 신청을 도와드리는 AI 상담사입니다. 먼저 성함을 알려주시겠어요?",
                "next_state": "name",
                "options": None
            }
        
        elif state == 'name':
            session_data['name'] = user_message
            return {
                "message": f"{session_data['name']}님, 반갑습니다! 현재 거주 지역은 어디신가요?",
                "next_state": "residence",
                "options": ["서울", "경기", "인천", "부산", "대구", "기타"]
            }
        
        elif state == 'residence':
            session_data['residence'] = user_message
            return {
                "message": "고용 형태를 선택해주세요.",
                "next_state": "employment",
                "options": ["정규직", "계약직", "자영업", "프리랜서", "학생", "무직"]
            }
        
        elif state == 'employment':
            session_data['employment'] = user_message
            if user_message in ["학생", "무직"]:
                session_data['income'] = 0
                return {
                    "message": "신용 상태는 어떠신가요?",
                    "next_state": "credit_check",
                    "options": ["양호", "보통", "미흡"]
                }
            return {
                "message": "월 소득은 대략 얼마인가요? (숫자만 입력해주세요, 단위: 만원)",
                "next_state": "income",
                "options": None
            }
        
        elif state == 'income':
            try:
                session_data['income'] = int(user_message) * 10000
            except:
                return {
                    "message": "숫자로 입력해주세요. 예: 300",
                    "next_state": "income",
                    "options": None
                }
            return {
                "message": "신용 상태는 어떠신가요?",
                "next_state": "credit_check",
                "options": ["양호", "보통", "미흡"]
            }
        
        elif state == 'credit_check':
            session_data['credit'] = user_message
            income = session_data.get('income', 0)
            
            # Filter cards based on income
            recommended_cards = [card for card in CARD_OPTIONS if card['min_income'] <= income]
            
            if not recommended_cards:
                return {
                    "message": "죄송합니다. 현재 조건에 맞는 카드가 없습니다.",
                    "next_state": "completed",
                    "options": None
                }
            
            return {
                "message": "고객님께 추천드리는 카드입니다:",
                "next_state": "card_options",
                "options": [card['name'] for card in recommended_cards],
                "card_recommendations": recommended_cards
            }
        
        elif state == 'card_options':
            session_data['selected_card'] = user_message
            return {
                "message": f"{user_message}를 선택하셨습니다. 신청을 진행하시겠습니까?",
                "next_state": "confirmation",
                "options": ["예", "아니오"]
            }
        
        elif state == 'confirmation':
            if user_message.lower() in ['예', 'yes']:
                return {
                    "message": f"신청이 완료되었습니다! {session_data.get('selected_card', '')} 신청이 접수되었습니다. 감사합니다!",
                    "next_state": "completed",
                    "options": None
                }
            else:
                return {
                    "message": "신청을 취소하셨습니다. 다시 시작하시려면 새로고침해주세요.",
                    "next_state": "completed",
                    "options": None
                }
        
        return {
            "message": "대화가 종료되었습니다.",
            "next_state": "completed",
            "options": None
        }

if __name__ == '__main__':
    server = HTTPServer(('localhost', 8000), ChatbotHandler)
    print('서버가 http://localhost:8000 에서 실행중입니다...')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n서버를 종료합니다.')
        server.shutdown()