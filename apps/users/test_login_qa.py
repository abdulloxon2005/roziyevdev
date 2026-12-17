"""Sprint 1 QA (#41, #42): login sahifasi uchun tester yozgan chegaraviy (edge-case) testlar.

Muallif: Rahimaliev Mardonali (tester).
Bu testlar PR #36 dagi o'zgarishlarni (#10) xavfsizlik va qulaylik tomondan tekshiradi.
"""
from django.test import TestCase
from django.urls import reverse

from apps.users.models import CustomUser, UserRole


class LoginEdgeCaseQATests(TestCase):
    EMAIL = 'qa.tester@roziyev.dev'
    PASSWORD = 'QaParol123!'

    def setUp(self):
        CustomUser.objects.create_user(
            email=self.EMAIL,
            username='qa_tester',
            password=self.PASSWORD,
            role=UserRole.STUDENT,
        )

    def post_login(self, email, password, **extra):
        return self.client.post(reverse('login'), {'email': email, 'password': password}, **extra)

    # TC-05: emailning katta-kichik harfi ahamiyatsiz
    def test_email_is_case_insensitive(self):
        response = self.post_login(self.EMAIL.upper(), self.PASSWORD)
        self.assertEqual(response.status_code, 302)

    # TC-06: mavjud bo'lmagan foydalanuvchi uchun ham bir xil xabar (kim ro'yxatdan o'tganini bilib bo'lmaydi)
    def test_unknown_user_gets_same_error_and_keeps_input(self):
        response = self.post_login('yoq@roziyev.dev', 'nimadir')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email yoki parol xato kiritildi!")
        self.assertContains(response, 'value="yoq@roziyev.dev"')

    # TC-07: xato parol javob sahifasida qaytib chiqmaydi
    def test_wrong_password_is_not_echoed_back(self):
        response = self.post_login(self.EMAIL, 'MaxfiyXatoParol987')
        self.assertNotContains(response, 'MaxfiyXatoParol987')

    # TC-08: saqlab qolingan email HTML sifatida ishlamaydi (XSS himoyasi)
    def test_kept_email_is_html_escaped(self):
        payload = '"><script>alert(1)</script>'
        response = self.post_login(payload, 'x')
        self.assertNotContains(response, '<script>alert(1)</script>')
        self.assertContains(response, '&quot;&gt;&lt;script&gt;')

    # TC-09: bo'sh maydonlar bilan yuborilganda sahifa xato bermaydi
    def test_empty_form_shows_error(self):
        response = self.post_login('', '')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email yoki parol xato kiritildi!")

    # TC-10: email oldi-ortidagi bo'sh joylar olib tashlanadi
    def test_email_with_spaces_is_trimmed(self):
        response = self.post_login('  ' + self.EMAIL + '  ', self.PASSWORD)
        self.assertEqual(response.status_code, 302)

    # TC-11: tizimga kirgan foydalanuvchi login sahifasini ochsa, kabinetga yo'naltiriladi
    def test_authenticated_user_is_redirected_from_login(self):
        self.client.login(username=self.EMAIL, password=self.PASSWORD)
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 302)

    # TC-12: sayt ichidagi ?next= manziliga qaytariladi
    def test_internal_next_url_is_respected(self):
        response = self.client.post(
            reverse('login') + '?next=/courses/',
            {'email': self.EMAIL, 'password': self.PASSWORD},
        )
        self.assertRedirects(response, '/courses/', fetch_redirect_response=False)

    # TC-13 (#44): ?next= tashqi saytga yo'naltirmaydi (open redirect himoyasi)
    def test_external_next_url_is_ignored(self):
        for bad in ('https://evil.example.com/', '//evil.example.com/', 'javascript:alert(1)'):
            with self.subTest(next=bad):
                self.client.logout()
                response = self.client.post(
                    reverse('login') + '?next=' + bad,
                    {'email': self.EMAIL, 'password': self.PASSWORD},
                )
                self.assertEqual(response.status_code, 302)
                self.assertFalse(response['Location'].startswith(('http', '//', 'javascript')))
