# Demo Guide

A 12 to 15 minute demo for the viva. It uses only sample data and works without the internet.

## The day before

1. Double-click `start.bat` once with the internet on. The first run installs the packages.
2. Test the webcam: log in as the student, open **DBMS Demo Exam** and click **Check camera**.
3. Decide how to show the certificate QR code (see "QR code on a phone").
4. Do the full demo once. Then stop the application, run `reset-demo.bat` and type `YES`. This deletes all data and brings the sample data back.

## Just before the demo

1. Close other programs that use the camera, such as Teams or Zoom.
2. Double-click `start.bat` and open http://localhost:8000.
3. Log in as the teacher in a normal browser window.
4. Log in as the student in an InPrivate or Incognito window. Two roles cannot share one window, because they share the login cookie.

| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | Admin@123 |
| Teacher | teacher@example.com | Teacher@123 |
| Student | student@example.com | Student@123 |

## The demo

### 1. Admin (1 minute)

- Log in as the admin. Show the counts, **Users** and **Subjects**.
- Open **Reports**: average score per subject and alerts by type.
- Say: "Every page and API checks the role on the server. Hiding a button is not security."

### 2. Teacher prepares an exam (3 minutes)

- Open **Questions** and click **Import from file**.
- Upload `backend/scripts/sample_data/import-demo-with-errors.csv`. It lists the wrong rows and saves nothing.
- Upload `backend/scripts/sample_data/import-demo.csv`. Four questions are added.
- Open **Exams**, then **DBMS Demo Exam**. Show the settings, questions and assigned student.
- Open **Live monitoring** and leave this page open.

### 3. Student takes the exam (4 minutes)

- In the student window, start **DBMS Demo Exam**. Check the camera, accept the rules and start.
- Answer two questions, then refresh the page. The answers and the correct time are still there.
- Say: "The deadline is stored on the server, so a refresh gives no extra time."
- Turn away from the camera for a few seconds. A warning appears.
- Press Alt+Tab to the teacher window. The alerts and the lower trust score are already there.
- Say: "The video never leaves the browser. Only the type and time of an alert are sent."
- Go back, answer the descriptive question in your own words and submit.

### 4. Teacher marks and publishes (2 minutes)

- Open **Results** of the exam, then **View answers**.
- Show the suggested marks and click **Use suggestion**, then **Save marks**.
- Say: "The suggestion is 70% text similarity and 30% keywords. The teacher always decides."
- If the trust score is below 60, choose a decision and save it.
- Go back to **Results** and click **Publish results**.

### 5. Student sees the result (2 minutes)

- Refresh the student dashboard and open the result.
- Download the scorecard and the certificate. The certificate appears only after a pass (40%).
- Scan the QR code, or type the certificate code at http://localhost:8000/verify.
- Open **My progress**: scores over time and weak topics.

### 6. Analytics (1 minute)

- As the teacher, open **DBMS Mid Term**, then **Results** and **Analytics**.
- Compare the difficulty set by the teacher with the real difficulty.

**OS Unit Test 2** is an extra example. Two answers need marks, and one student has a low trust score and needs a decision before the results can be published.

## QR code on a phone

1. Turn on the phone's hotspot and connect the laptop to it.
2. Start the application in a terminal with `.\start.bat --lan`. Allow Python in the Windows firewall message.
3. Download the certificate after this step, because the QR code contains the current network address.

Others in the same network can then open the application, so use your own hotspot and not the college Wi-Fi. Without a phone, type the code on the verification page.

## If something goes wrong

| Problem | What to do |
|---|---|
| The camera does not start | Close other programs that use it and reload. As a backup, create an exam with **Use webcam proctoring** turned off |
| "You can take this exam only once" | Create a new exam, or run `reset-demo.bat` |
| Port 8000 is busy | Close the other server window, or use `.\start.bat --port 8001` |
| Results cannot be published | Read the line under the title. It says what is missing |
| The phone cannot open the QR link | Type the code on the verification page |

## Likely viva questions

| Question | Short answer |
|---|---|
| Why is the timer safe? | The deadline is saved in the database at the start. The server rejects late answers and submits expired attempts itself |
| What happens in two tabs? | The newest tab gets a new session token. The older tab is locked |
| How are faces detected? | MediaPipe's BlazeFace model runs in the browser through WebAssembly |
| Can a student avoid proctoring? | A second device or a skilled user changing the browser code cannot be fully detected. The system flags, and the teacher decides |
| How are marks suggested? | TF-IDF turns both answers into word vectors, and cosine similarity compares them. Keywords add 30% |
| How are passwords stored? | As salted bcrypt hashes. The login token is in an HttpOnly cookie |
| Why SQLite? | It needs no server and is enough for a demo. SQLAlchemy lets the project move to MySQL |
| Why WebSockets? | The server can send an alert to the teacher at once, without repeated requests |
| Is the certificate safe from forgery? | The code is random, and the verification page shows the original details from the database |
