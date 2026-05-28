from django.shortcuts import render,get_object_or_404
import os
import base64
import requests
from django.core.files.storage import FileSystemStorage
from main.service.ws_pdf_api  import sign_pdf_ws
import base64
from .models import CustomUser,PersonalInfo
from django.shortcuts import render,redirect
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.contrib.auth import login,logout,authenticate
from django.contrib.auth import authenticate, login as auth_login
from django.conf import settings
from django.http import FileResponse
from reportlab.pdfgen import canvas

User = get_user_model()

# Create your views here.
def register(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")

        # Check password match
        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return redirect("register")

        # Check username exists
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect("register")

        # Check email exists
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return redirect("register")

        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        user.save()

        messages.success(request, "Account created successfully")
        return redirect("login")

    return render(request,'core/register.html')

def login(request):
    if request.method == "POST":

        email = request.POST.get("email")
        password = request.POST.get("password")
        print("POST DATA:", request.POST)

        print("EMAIL:", email)
        print("PASSWORD:", password)

        # check email exists
        if not CustomUser.objects.filter(email=email).exists():
            messages.error(request, "Email does not exist")
            return redirect("login")

        # get username from email
        user_obj = CustomUser.objects.get(email=email)
        username = user_obj.username

        # authenticate using username + password
        user = authenticate(request, username=username, password=password)
        print("AUTH RESULT:", user)

        if user is not None:
            auth_login(request, user)
            messages.success(request, "Login successful")
            return redirect("dashboard")

        else:
            messages.error(request, "Invalid password")
            return redirect("login")

    return render(request, "core/login.html")

def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully")
    return redirect("login")

def dashboard(request):
    return render(request,'core/dashboard.html')

def list_form(request):
    data = PersonalInfo.objects.all().order_by('-created_at')
    return render(request, 'core/formsign.html', {'data': data})

# def formsign(request):
#     return render(request,'core/addform.html')

def pdfsign(request):
    if request.method == "POST":

        if request.FILES.get("pdf"):

            pdf_file = request.FILES["pdf"]

            # =========================
            # SAVE UPLOADED PDF
            # =========================
            folder_path = os.path.join(settings.MEDIA_ROOT, "uploaded_pdfs")
            os.makedirs(folder_path, exist_ok=True)

            fs = FileSystemStorage(location=folder_path)

            uploaded_name = fs.save(pdf_file.name, pdf_file)

            uploaded_path = os.path.join(folder_path, uploaded_name)

            # =========================
            # SIGN PDF VIA WEBSOCKET
            # =========================
            signed_response = sign_pdf_ws(uploaded_path)

            # =========================
            # SAVE SIGNED PDF
            # =========================
            signed_name = f"signed_{uploaded_name}"

            signed_path = os.path.join(folder_path, signed_name)

            with open(signed_path, "wb") as f:
                f.write(base64.b64decode(signed_response))

            return render(request, "core/success.html", {
                "signed_pdf": f"/media/uploaded_pdfs/{signed_name}"
            })
    return render(request,'core/pdfsign.html')
# ==============================================================

def personal_info_view(request):

    if request.method == "POST":

        # 1. Save form data
        obj = PersonalInfo.objects.create(
            first_name=request.POST.get("first_name"),
            last_name=request.POST.get("last_name"),
            email=request.POST.get("email"),
            phone_number=request.POST.get("phone_number"),
            date_of_birth=request.POST.get("date_of_birth"),
            gender=request.POST.get("gender"),
            address=request.POST.get("address"),
            document_type=request.POST.get("document_type"),
        )

        # 2. Create PDF
        folder = os.path.join(settings.MEDIA_ROOT, "generated_pdfs")
        os.makedirs(folder, exist_ok=True)

        file_name = f"{obj.pk}_{obj.first_name}.pdf"
        file_path = os.path.join(folder, file_name)

        p = canvas.Canvas(file_path)
        p.setFont("Helvetica-Bold", 14)
        p.drawString(200, 800, "Personal Information Form")

        p.setFont("Helvetica", 12)
        p.drawString(100, 750, f"Name: {obj.first_name} {obj.last_name}")
        p.drawString(100, 730, f"Email: {obj.email}")
        p.drawString(100, 710, f"Phone: {obj.phone_number}")
        p.drawString(100, 690, f"DOB: {obj.date_of_birth}")
        p.drawString(100, 670, f"Gender: {obj.gender}")
        p.drawString(100, 650, f"Address: {obj.address}")
        p.drawString(100, 630, f"Document Type: {obj.document_type}")

        p.save()

        # 3. SIGN PDF VIA WEBSOCKET
        signed_response = sign_pdf_ws(file_path)

        signed_file_name = f"signed_{file_name}"
        signed_file_path = os.path.join(folder, signed_file_name)

        # 4. SAVE SIGNED FILE
        if signed_response:

            try:
                # CASE 1: server returns base64
                signed_pdf_bytes = base64.b64decode(signed_response)

                with open(signed_file_path, "wb") as f:
                    f.write(signed_pdf_bytes)

            except Exception:
                # CASE 2: server returns raw binary
                with open(signed_file_path, "wb") as f:
                    f.write(signed_response.encode() if isinstance(signed_response, str) else signed_response)

            obj.pdf_file = f"generated_pdfs/{signed_file_name}"

        else:
            # fallback original
            obj.pdf_file = f"generated_pdfs/{file_name}"

        obj.save()

        return redirect("list_form")

    return render(request, "core/addform.html")

def personal_info_list(request):
    data = PersonalInfo.objects.all().order_by("-created_at")
    return render(request, "core/list.html", {"data": data})

def personal_info_edit(request, pk):
    obj = PersonalInfo.objects.get(id=pk)

    if request.method == "POST":
        obj.first_name = request.POST.get("first_name")
        obj.last_name = request.POST.get("last_name")
        obj.email = request.POST.get("email")
        obj.phone_number = request.POST.get("phone_number")
        obj.date_of_birth = request.POST.get("date_of_birth")
        obj.gender = request.POST.get("gender")
        obj.address = request.POST.get("address")
        obj.document_type = request.POST.get("document_type")
        obj.save()

        return redirect("list_form")

    return render(request, "core/editform.html", {"obj": obj})

def personal_info_delete(request, pk):
    obj = PersonalInfo.objects.get(id=pk)

    if request.method == "POST":
        obj.delete()
        return redirect("list_form")

    return render(request, "core/delete.html", {"obj": obj})

def view_pdf(request, pk):
    obj = get_object_or_404(PersonalInfo, pk=pk)
    return FileResponse(obj.pdf_file.open(), content_type='application/pdf')



# ====================================================================