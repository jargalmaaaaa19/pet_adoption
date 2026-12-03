from types import SimpleNamespace

from user_profile import UserProfile


def test_user_profile_creation():
    user = SimpleNamespace(name="Бат", email="бат@example.com")
    profile = UserProfile(user, "Зураг", "Би веб хөгжүүлэгч")
    assert profile.user.name == "Бат"
    assert profile.avatar == "Зураг"
    assert profile.bio == "Би веб хөгжүүлэгч"