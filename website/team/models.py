import datetime
from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from utils.image_utils import build_upload_path, process_image_upload

def current_year():
    return datetime.date.today().year

def max_value_current_year(value):
    return MaxValueValidator(current_year())(value)

def content_file_name(instance, filename):
    return build_upload_path('images', str(instance.name))

class Members(models.Model):
    name = models.CharField(max_length=100)
    branch = models.CharField(max_length=50)
    designation = models.CharField(max_length=100)
    batch_year = models.PositiveIntegerField(
        default=current_year(), validators=[MinValueValidator(2016), MaxValueValidator(2050)])
    url_Facebook = models.URLField()
    url_LinkedIn = models.URLField()
    mobile = models.CharField(max_length=13)
    image = models.ImageField(upload_to=content_file_name)
    # TODO
    # AUTOGENERATE DATETIME
    created_at = models.DateTimeField(auto_now=False, auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, auto_now_add=False)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Convert new uploads to WebP (max 600px) and delete the old file first.
        process_image_upload(
            self,
            'image',
            max_dim=600,
            stable_stem=str(self.name),
        )
        super(Members, self).save(*args, **kwargs)

    def get_cname(self):
        class_name = "Member"
        return class_name

    class Meta:
        managed = True
        ordering = ['-created_at']
        db_table = 'members'
        verbose_name_plural = 'Members'


def banner_file_name(instance, filename):
    return build_upload_path('images', 'teamheader')


class TeamBanner(models.Model):
    title = models.CharField(max_length=100, default='Team Header Banner')
    image = models.ImageField(upload_to=banner_file_name)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        process_image_upload(
            self,
            'image',
            max_dim=1920,
            stable_stem='teamheader',
        )
        super(TeamBanner, self).save(*args, **kwargs)

    class Meta:
        ordering = ['-updated_at', '-id']
        verbose_name = 'Team Banner'
        verbose_name_plural = 'Team Banners'