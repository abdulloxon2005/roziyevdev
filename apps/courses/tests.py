from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Category, Course, CourseLevel


class CoursesAPITests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Mobil Dasturlash",
            slug="mobil-dasturlash",
            icon="fa-solid fa-mobile",
            description="Mobil ilovalar yaratish",
        )
        self.course = Course.objects.create(
            title="Flutter Test Kursi",
            slug="flutter-test-kursi",
            category=self.category,
            short_description="Flutter kursi tavsifi",
            description="Batafsil ma'lumot",
            level=CourseLevel.BEGINNER,
            price=200000,
            is_free=False,
            is_published=True,
        )

    def test_category_list_api(self):
        url = reverse('api_category_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_course_list_api(self):
        url = reverse('api_course_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertEqual(len(response.data['results']), 1)

    def test_course_detail_api(self):
        url = reverse('api_course_detail', kwargs={'slug': self.course.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], "Flutter Test Kursi")


class CoursesWebViewsTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Algoritmlar",
            slug="algoritmlar",
            icon="fa-solid fa-code",
            description="Algoritmlar",
        )
        self.course = Course.objects.create(
            title="Algoritmlar Asoslari",
            slug="algoritmlar-asoslari",
            category=self.category,
            short_description="Qisqa ma'lumot",
            description="To'liq ma'lumot",
            level=CourseLevel.BEGINNER,
            price=0,
            is_free=True,
            is_published=True,
        )

    def test_home_page_renders(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "roziyev")
        self.assertContains(response, "Mobil Dasturlash")

    def test_courses_list_page_renders(self):
        response = self.client.get(reverse('course_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Algoritmlar Asoslari")

    def test_course_detail_page_renders(self):
        response = self.client.get(reverse('course_detail', kwargs={'slug': self.course.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Algoritmlar Asoslari")
        self.assertContains(response, "Bepul Kurs")


class CoursesAPIFilterTests(APITestCase):
    """Sprint 1 (#13): kurslar API filtrlari, qidiruv va xato holatlari."""

    @classmethod
    def setUpTestData(cls):
        cls.mobile = Category.objects.create(name="Mobil", slug="mobil", description="Mobil ilovalar")
        cls.backend = Category.objects.create(name="Backend", slug="backend", description="Server dasturlash")
        cls.hidden_category = Category.objects.create(
            name="Yopiq yo'nalish", slug="yopiq", description="Faol emas", is_active=False,
        )
        cls.flutter = Course.objects.create(
            title="Flutter Asoslari",
            slug="flutter-asoslari",
            category=cls.mobile,
            short_description="Flutter bilan birinchi ilova",
            description="Mobil ilovalar yaratish",
            level=CourseLevel.BEGINNER,
            price=0,
            is_free=True,
            is_published=True,
        )
        cls.django = Course.objects.create(
            title="Django REST",
            slug="django-rest",
            category=cls.backend,
            short_description="REST API yozish",
            description="Backend dasturlash",
            level=CourseLevel.ADVANCED,
            price=300000,
            is_free=False,
            is_published=True,
            is_featured=True,
        )
        cls.draft = Course.objects.create(
            title="Qoralama Kurs",
            slug="qoralama-kurs",
            category=cls.backend,
            short_description="Hali tayyor emas",
            description="Qoralama",
            is_published=False,
        )

    def titles(self, params=None):
        response = self.client.get(reverse('api_course_list'), params or {})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return sorted(item['title'] for item in response.data['results'])

    def test_unpublished_course_is_hidden_from_list(self):
        self.assertEqual(self.titles(), ["Django REST", "Flutter Asoslari"])

    def test_filter_by_category(self):
        self.assertEqual(self.titles({'category': 'mobil'}), ["Flutter Asoslari"])

    def test_filter_by_level(self):
        self.assertEqual(self.titles({'level': CourseLevel.ADVANCED}), ["Django REST"])

    def test_filter_by_price(self):
        self.assertEqual(self.titles({'is_free': 'true'}), ["Flutter Asoslari"])
        self.assertEqual(self.titles({'is_free': 'false'}), ["Django REST"])

    def test_filter_featured(self):
        self.assertEqual(self.titles({'featured': 'true'}), ["Django REST"])

    def test_search_by_title_and_description(self):
        self.assertEqual(self.titles({'search': 'Flutter'}), ["Flutter Asoslari"])
        self.assertEqual(self.titles({'search': 'Backend'}), ["Django REST"])

    def test_draft_course_detail_returns_404(self):
        url = reverse('api_course_detail', kwargs={'slug': self.draft.slug})
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_unknown_course_detail_returns_404(self):
        url = reverse('api_course_detail', kwargs={'slug': 'mavjud-emas'})
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_inactive_category_is_hidden(self):
        response = self.client.get(reverse('api_category_list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [item['slug'] for item in response.data]
        self.assertIn('mobil', slugs)
        self.assertNotIn('yopiq', slugs)

    def test_home_page_has_mobile_hero_class(self):
        # Sprint 1 (#14): hero bo'limi telefon uchun alohida uslubga ega
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'hero-section')


class CoursesAPIOrderingTests(APITestCase):
    """Sprint 2 (#35): kurslar API'sida ?ordering= parametri."""

    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="Backend", slug="backend-ord", description="Server")
        data = [
            ("Python Asoslari", "python-asoslari", 0, True, "4.20", 500),
            ("Django REST", "django-rest-ord", 300000, False, "4.90", 120),
            ("PostgreSQL", "postgresql-ord", 150000, False, "4.50", 300),
        ]
        for title, slug, price, free, rating, students in data:
            Course.objects.create(
                title=title, slug=slug, category=cat, short_description=title, description=title,
                price=price, is_free=free, rating=rating, students_count=students, is_published=True,
            )

    def order(self, value):
        response = self.client.get(reverse('api_course_list'), {'ordering': value})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return [item['title'] for item in response.data['results']]

    def test_order_by_price_ascending(self):
        self.assertEqual(self.order('price'), ["Python Asoslari", "PostgreSQL", "Django REST"])

    def test_order_by_price_descending(self):
        self.assertEqual(self.order('-price'), ["Django REST", "PostgreSQL", "Python Asoslari"])

    def test_order_by_rating_descending(self):
        self.assertEqual(self.order('-rating'), ["Django REST", "PostgreSQL", "Python Asoslari"])

    def test_order_by_students_count(self):
        self.assertEqual(self.order('-students_count'), ["Python Asoslari", "PostgreSQL", "Django REST"])

    def test_ordering_combines_with_filters(self):
        response = self.client.get(reverse('api_course_list'), {'is_free': 'false', 'ordering': 'price'})
        self.assertEqual([i['title'] for i in response.data['results']], ["PostgreSQL", "Django REST"])

    def test_unknown_ordering_field_is_ignored(self):
        # ruxsat etilmagan maydon (masalan, maxfiy) bo'yicha tartiblash xato bermaydi va e'tiborsiz qoladi
        response = self.client.get(reverse('api_course_list'), {'ordering': 'instructor__password'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 3)
