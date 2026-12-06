from django.contrib.auth.models import User
from django.db import models

from getting_started.models import Level, SubTopic, Topic


class Problem(models.Model):
    DIFFICULTY_CHOICES = (
        ('Easy', 'Easy'),
        ('Medium', 'Medium'),
        ('Hard', 'Hard'),
    )

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    difficulty = models.CharField(max_length=16, choices=DIFFICULTY_CHOICES, default='Easy')

    level = models.ForeignKey(
        Level, null=True, blank=True, on_delete=models.SET_NULL, related_name='problems'
    )
    topic = models.ForeignKey(
        Topic, null=True, blank=True, on_delete=models.SET_NULL, related_name='problems'
    )
    subtopic = models.ForeignKey(
        SubTopic, null=True, blank=True, on_delete=models.SET_NULL, related_name='problems'
    )
    order = models.PositiveIntegerField(default=0)

    description = models.TextField()
    input_format = models.TextField(blank=True, default='')
    output_format = models.TextField(blank=True, default='')
    constraints = models.TextField(blank=True, default='')
    hints = models.TextField(blank=True, default='')

    time_limit_ms = models.PositiveIntegerField(default=2000)
    memory_limit_mb = models.PositiveIntegerField(default=256)

    starter_code_cpp = models.TextField(blank=True, default='')
    starter_code_python = models.TextField(blank=True, default='')
    starter_code_java = models.TextField(blank=True, default='')
    starter_code_js = models.TextField(blank=True, default='')

    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['level_id', 'order', 'id']

    def __str__(self):
        return f"[{self.difficulty}] {self.title}"


class TestCase(models.Model):
    problem = models.ForeignKey(
        Problem, on_delete=models.CASCADE, related_name='testcases'
    )
    input_data = models.TextField(blank=True, default='')
    expected_output = models.TextField(blank=True, default='')
    explanation = models.TextField(blank=True, default='')
    is_sample = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-is_sample', 'order', 'id']

    def __str__(self):
        kind = 'Example' if self.is_sample else 'Hidden'
        return f"{self.problem.title} - {kind} #{self.order or self.id}"


class Submission(models.Model):
    LANGUAGE_CHOICES = (
        ('cpp', 'C++ (G++ 17)'),
        ('python', 'Python 3'),
        ('java', 'Java'),
        ('javascript', 'JavaScript (Node.js)'),
    )

    STATUS_CHOICES = (
        ('Accepted', 'Accepted'),
        ('Wrong Answer', 'Wrong Answer'),
        ('Time Limit Exceeded', 'Time Limit Exceeded'),
        ('Runtime Error', 'Runtime Error'),
        ('Compilation Error', 'Compilation Error'),
    )

    user = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='coding_submissions',
    )
    problem = models.ForeignKey(
        Problem, on_delete=models.CASCADE, related_name='submissions'
    )
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES)
    code = models.TextField()
    status = models.CharField(max_length=32, choices=STATUS_CHOICES)
    passed_testcases = models.PositiveIntegerField(default=0)
    total_testcases = models.PositiveIntegerField(default=0)
    runtime_ms = models.PositiveIntegerField(null=True, blank=True)
    error_output = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        username = self.user.username if self.user else 'guest'
        return f"{username} | {self.problem.slug} | {self.language} | {self.status}"
