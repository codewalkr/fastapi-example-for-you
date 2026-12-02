import re
import uuid

from db.schemas.captcha_schemas import Captcha

FORM = {"name": "Jane Doe", "email": "jane@example.com", "message": "Hello there"}

def get_captcha_id(page_html: str) -> str:
    return re.search(r'name="captcha_id" value="([0-9a-f-]+)"', page_html).group(1)

def test_contact_page_shows_captcha(client):
    page = client.get("/contact")
    assert page.status_code == 200
    captcha_id = get_captcha_id(page.text)
    image = client.get(f"/captcha/{captcha_id}.png")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"

def test_captcha_answer_is_not_in_the_page(client, session):
    page = client.get("/contact")
    captcha = session.get(Captcha, uuid.UUID(get_captcha_id(page.text)))
    assert captcha.text not in page.text

def test_wrong_captcha_keeps_form_values(client):
    captcha_id = get_captcha_id(client.get("/contact").text)
    response = client.post("/contact", data=FORM | {"captcha_id": captcha_id, "captcha_text": "wrong"})
    assert response.status_code == 400
    assert "didn&#39;t match" in response.text
    assert 'value="Jane Doe"' in response.text
    assert get_captcha_id(response.text) != captcha_id  # a fresh CAPTCHA

def test_message_sent_with_correct_captcha(client, session, capsys):
    captcha_id = get_captcha_id(client.get("/contact").text)
    answer = session.get(Captcha, uuid.UUID(captcha_id)).text
    response = client.post("/contact", data=FORM | {"captcha_id": captcha_id, "captcha_text": answer.upper()})
    assert response.status_code == 200
    assert "Message Sent" in response.text
    email = capsys.readouterr().out
    assert "To: hello@exampleforyou.net" in email and "Hello there" in email

def test_captcha_cannot_be_reused(client, session):
    captcha_id = get_captcha_id(client.get("/contact").text)
    answer = session.get(Captcha, uuid.UUID(captcha_id)).text
    data = FORM | {"captcha_id": captcha_id, "captcha_text": answer}
    assert client.post("/contact", data=data).status_code == 200
    assert client.post("/contact", data=data).status_code == 400
