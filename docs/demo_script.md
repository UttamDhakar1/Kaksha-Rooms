# Demo script (≤ 3 minutes)

**Before recording:** run `bash scripts/reset_demo.sh` for a clean room (no pending drafts).
Open two browser windows: desktop (teacher) and a phone-sized one (DevTools → iPhone 12/13) for the parent.

| Time | Screen | What to show / say |
|---|---|---|
| **0:00–0:15** | Landing page | "It's exam season. Parents are blind until results day, and teachers drown in WhatsApp messages. Kaksha Rooms puts the teacher, students, parents and AI agents in one room." |
| **0:15–0:50** | Teacher → Upload test marks | Enter as **Meera Iyer**. The sample "Rotational Motion" CSV is prefilled. Click **Upload & draft updates**. "The Progress Agent on Amazon Bedrock reads each student's last three tests and drafts a parent update, in each parent's language." Point at the 4 cards with **AI draft** badges and the activity feed: "Progress Agent drafted 4 updates · pending approval". |
| **0:50–1:10** | Approval Queue | Open **Kabir's** card (Hindi, his marks are slipping). Edit one line, keep "Add voice note" ticked, click **Approve edited**. Flip another card EN ↔ हि to show a redraft. Say: "Nothing reaches a parent until the teacher approves. That's enforced in the backend, not just the UI." |
| **1:10–1:35** | Parent view, phone size | Switch → Parent → **Gurpreet Singh** (Kabir's parent, Hindi). Show the approved update with "Approved by Meera Iyer", the voice note player and the score trend. "Pending drafts and the student's doubts never appear here." |
| **1:35–2:00** | Student view | Switch → Student → **Diya Nair**. Point at the 🔒 label "Private: only you and your teacher see this". Ask: *"On a banked road, why is there a speed where no friction is needed?"* The Doubt Agent gives a **hint**. Click **Still stuck? Show full solution**. Show the score chart with the dashed **AIR-500 profile (synthetic)** curve. |
| **2:00–2:20** | Teacher → Class Insights | Click **Regenerate**. "The Insights Agent reads the class's doubts and per-topic marks: the class is stuck on Friction and Conservation of energy, with a 10-minute classroom fix." |
| **2:20–2:45** | Activity feed + architecture | Scroll the activity feed (agents and humans in one timeline). Cut to `docs/architecture.md`: CloudFront → API Gateway → Lambda → DynamoDB / Bedrock / Polly / S3. |
| **2:45–3:00** | Close | "Built on Bedrock, Lambda, API Gateway, DynamoDB, S3, CloudFront and Polly. Synthetic data, AI always labelled, teacher always in control. Next: WhatsApp delivery and real coaching-centre pilots." |
