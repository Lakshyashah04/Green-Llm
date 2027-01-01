from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health(): assert client.get('/health').json()['status']=='ok'
def test_chat_and_receipt():
    r=client.post('/api/chat',json={'prompt':'Explain green software in one paragraph','mode':'automatic'}); assert r.status_code==200; data=r.json(); assert data['request_id']; assert data['carbon']['measurement_method']; assert client.get('/api/receipts/'+data['request_id']).status_code==200
