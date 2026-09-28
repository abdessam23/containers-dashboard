from django.db import models

# Create your models here.
class Student(models.model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    file_cv = models.TextField(max_length=200)
    embedenvector = VectorField(demonsion =332)

