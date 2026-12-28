from flask import Flask,render_template,request,redirect,session,flash
from database import SessionLocal,Base,engine
import models
import PyPDF2
import json
import docx
from ai import analyze_resume
import os
from dotenv import load_dotenv
load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024
Base.metadata.create_all(bind=engine)

#Home
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect('/dashboard')
    return redirect('/login')

#Signup
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    db=SessionLocal()
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        if not email or not password:
            flash('Email and password are required.', 'error')
            db.close()
            return redirect('/signup')
        if confirm_password is not None and password != confirm_password:
            flash('Passwords do not match.', 'error')
            db.close()
            return redirect('/signup')
        existing_user = db.query(models.User).filter_by(email=email).first()
        if existing_user:
            flash('An account with this email already exists.', 'error')
            db.close()
            return redirect('/signup')
        new_user = models.User(email=email, password=password)
        db.add(new_user)
        db.commit()
        db.close()
        flash('Account created. Please log in.', 'success')
        return redirect('/login')
    return render_template('signup.html')

#Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    db=SessionLocal()
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        existing_user = db.query(models.User).filter_by(email=email, password=password).first()
        if existing_user:
            session['user_id'] = existing_user.email
            return redirect('/dashboard')
        else:
            return "Invalid credentials!"
    return render_template('login.html')

#Dashboard
@app.route('/dashboard',methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    result=None
    uploaded_filename=None
    if request.method == 'POST':
        user_goal=(request.form.get('role') or '').strip()
        resume_text=(request.form.get('resume') or '').strip()
        file=request.files.get('file')

        # Extract text from a PDF or DOCX upload.
        if file and file.filename:
            filename=file.filename.lower()
            try:
                if filename.endswith('.pdf'):
                    pdf_reader=PyPDF2.PdfReader(file)
                    text="\n".join(
                        page.extract_text() or ""
                        for page in pdf_reader.pages
                    ).strip()
                    if text:
                        resume_text=text
                        uploaded_filename=file.filename
                    else:
                        result={"error": "The PDF contains no readable text. Upload a text-based PDF or paste the resume text."}
                elif filename.endswith('.docx'):
                    doc=docx.Document(file)
                    text="\n".join(
                        paragraph.text
                        for paragraph in doc.paragraphs
                        if paragraph.text.strip()
                    ).strip()
                    if text:
                        resume_text=text
                        uploaded_filename=file.filename
                    else:
                        result={"error": "The DOCX file contains no readable text."}
                else:
                    result={"error": "Unsupported file type. Please upload a PDF or DOCX resume."}
            except Exception as e:
                result={"error": f"Error reading resume file: {str(e)}"}

        if not user_goal:
            flash('Please enter your target role.', 'error')
        elif not resume_text:
            if result is None:
                result={"error": "Please paste your resume text or upload a PDF/DOCX file."}
        else:
            try:
                result=analyze_resume(resume_text,user_goal)
                if not isinstance(result, dict):
                    result={"error": "The resume analysis returned an invalid response."}
                elif not result.get("error"):
                    db=SessionLocal()
                    user=db.query(models.User).filter_by(email=session['user_id']).first()
                    new_report=models.Reports(
                        userid=user.id,
                        resume_text=resume_text,
                        result=json.dumps(result)
                    )
                    db.add(new_report)
                    db.commit()
                    db.close()
            except Exception as e:
                result={"error": f"AI Error analyzing resume: {str(e)}"}

    return render_template(
        'dashboard.html',
        user=session['user_id'],
        result=result,
        uploaded_filename=uploaded_filename
    )

#History
@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect('/login')
    db=SessionLocal()
    user=db.query(models.User).filter_by(email=session['user_id']).first()
    reports=db.query(models.Reports).filter_by(userid=user.id).all()

    #convert result from JSON string to dict for each report
    parsed_reports=[]
    for r in reports:
       try:
           parsed_result=json.loads(r.result)
       except:
           parsed_result=[]

       parsed_reports.append({
           "id":r.id,
           "resume":r.resume_text,
           "result":parsed_result
       })
    return render_template('history.html',user=session['user_id'],reports=parsed_reports)   

#Show a saved analysis owned by the signed-in user.
@app.route('/history/<int:report_id>')
def view_report(report_id):
    if 'user_id' not in session:
        return redirect('/login')

    db=SessionLocal()
    user=db.query(models.User).filter_by(email=session['user_id']).first()
    if user is None:
        db.close()
        return redirect('/login')

    report=db.query(models.Reports).filter_by(
        id=report_id,
        userid=user.id
    ).first()
    if report is None:
        db.close()
        flash('Report not found.', 'error')
        return redirect('/history')

    try:
        result=json.loads(report.result)
    except (TypeError, json.JSONDecodeError):
        result={}
    db.close()
    return render_template(
        'report.html',
        user=session['user_id'],
        report=report,
        result=result
    )

#Delete a report owned by the signed-in user.
@app.route('/history/<int:report_id>/delete', methods=['POST'])
def delete_report(report_id):
    if 'user_id' not in session:
        return redirect('/login')

    db=SessionLocal()
    user=db.query(models.User).filter_by(email=session['user_id']).first()
    if user is None:
        db.close()
        return redirect('/login')

    report=db.query(models.Reports).filter_by(
        id=report_id,
        userid=user.id
    ).first()
    if report is None:
        flash('Report not found.', 'error')
    else:
        db.delete(report)
        db.commit()
        flash('Analysis deleted.', 'success')
    db.close()
    return redirect('/history')

#Delete all reports belonging to the signed-in user.
@app.route('/history/delete-all', methods=['POST'])
def delete_all_reports():
    if 'user_id' not in session:
        return redirect('/login')

    db=SessionLocal()
    user=db.query(models.User).filter_by(email=session['user_id']).first()
    if user is None:
        db.close()
        return redirect('/login')

    deleted_count=db.query(models.Reports).filter_by(userid=user.id).delete(
        synchronize_session=False
    )
    db.commit()
    db.close()
    if deleted_count:
        flash(f'Deleted {deleted_count} analysis report(s).', 'success')
    else:
        flash('There are no analysis reports to delete.', 'warning')
    return redirect('/history')

#Logout
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect('/login')

if __name__ == "__main__":
    app.run(debug=True)