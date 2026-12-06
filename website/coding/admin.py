from django.contrib import admin
from .models import Problem, TestCase, Submission


class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 1
    fields = ('is_sample', 'order', 'input_data', 'expected_output', 'explanation')


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ('title', 'difficulty', 'level', 'topic', 'subtopic', 'is_published', 'order')
    list_filter = ('difficulty', 'level', 'is_published')
    search_fields = ('title', 'slug', 'description')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [TestCaseInline]


@admin.register(TestCase)
class TestCaseAdmin(admin.ModelAdmin):
    list_display = ('problem', 'is_sample', 'order')
    list_filter = ('is_sample', 'problem')


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('problem', 'user', 'language', 'status', 'passed_testcases', 'total_testcases', 'runtime_ms', 'created_at')
    list_filter = ('status', 'language', 'problem')
    search_fields = ('user__username', 'problem__title')
    readonly_fields = ('created_at',)
