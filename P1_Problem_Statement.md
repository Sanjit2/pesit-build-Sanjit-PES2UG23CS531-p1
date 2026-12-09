# P1. Failed delivery triage

Data files in this folder: `p1_delivery_attempts.csv`

Our hubs log every delivery attempt. Some shipments fail because the customer is unreachable, the address is wrong, the customer refuses the parcel, or it arrives damaged. Each evening, the operations team needs to know what to do next with every shipment that isn't delivered yet.

Build a small web app that reads the attempts file and decides the next action for each shipment: **retry tomorrow**, **return to seller**, or **escalate to support**. A shipment can be retried at most 3 times. Damaged parcels go to support. Refused parcels go back to the seller. The app must show the decision and reason for each shipment in the browser, with a filter by hub.

## Rules

- You have **1** **hour**. Any language, any AI tool.  
- Your solution must **open in a browser** at a local URL. Streamlit or plain Flask are good options, but any stack is fine. One plain page with a table is enough. No marks for styling.  
- Data files must load from your repo folder, not from fixed paths on your laptop.  
- Create a **public GitHub repo** named `pesit-build-<your-name>-<student-id>-p1` and paste its link in the submission form **by 2:45 PM**. Commits after that do not count.  
- Commit as you go: at least **3 commits**, not one upload at the end.  
- This problem is **deliberately incomplete**.  Make suitable assumptions and write them down in your SUBMIT.md.  
- Your `SUBMIT.md` must have five short sections: **How to run** (one command plus the exact URL), **Assumptions I made**, **One thing the AI got wrong and how I caught it**, **One bug I hit and how I fixed it**, **What I would do with more time**.

## Words you need

- **Shipment:** one parcel being delivered to a customer. `shipment_id` is its unique ID.  
- **Hub:** a local warehouse that riders start their deliveries from.  
- **Rider:** the person who delivers the parcel.