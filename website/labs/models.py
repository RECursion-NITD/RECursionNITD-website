from django.contrib.auth.models import User
from django.db import models

from getting_started.models import Level, SubTopic, Topic


class Lab(models.Model):
    CATEGORY_CHOICES = (
        ('DBMS & SQL', 'DBMS & SQL'),
        ('Operating Systems', 'Operating Systems'),
        ('Computer Networks', 'Computer Networks'),
        ('Git & Dev Tools', 'Git & Dev Tools'),
        ('System Design & OOD', 'System Design & OOD'),
    )

    LAB_TYPE_CHOICES = (
        ('sql', 'Interactive SQL Lab'),
        ('terminal', 'Interactive Terminal / Systems Lab'),
    )

    DIFFICULTY_CHOICES = (
        ('Beginner', 'Beginner'),
        ('Intermediate', 'Intermediate'),
        ('Advanced', 'Advanced'),
    )

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    category = models.CharField(max_length=60, choices=CATEGORY_CHOICES, default='DBMS & SQL')
    lab_type = models.CharField(max_length=20, choices=LAB_TYPE_CHOICES, default='sql')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='Beginner')
    estimated_minutes = models.PositiveIntegerField(default=20)

    level = models.ForeignKey(
        Level, null=True, blank=True, on_delete=models.SET_NULL, related_name='labs'
    )
    topic = models.ForeignKey(
        Topic, null=True, blank=True, on_delete=models.SET_NULL, related_name='labs'
    )
    subtopic = models.ForeignKey(
        SubTopic, null=True, blank=True, on_delete=models.SET_NULL, related_name='labs'
    )

    summary = models.TextField(blank=True, default='')
    scenario_markdown = models.TextField(blank=True, default='')
    initial_state_json = models.JSONField(default=dict, blank=True)

    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"[{self.category}] {self.title}"


class LabTask(models.Model):
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name='tasks')
    order = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=200)
    instruction = models.TextField()
    hint = models.TextField(blank=True, default='')
    starter_code = models.TextField(blank=True, default='')
    validation_rule = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.lab.slug} - Task {self.order}: {self.title}"


class LabSession(models.Model):
    user = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.CASCADE, related_name='lab_sessions'
    )
    anon_key = models.CharField(max_length=64, blank=True, default='', db_index=True)
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name='sessions')
    state_json = models.JSONField(default=dict, blank=True)
    completed_task_ids = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        owner = self.user.username if self.user else (self.anon_key[:8] or 'guest')
        return f"{owner} @ {self.lab.slug} ({len(self.completed_task_ids)} done)"
