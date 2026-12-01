# SUOMSIANG MINER (Windows)

แอปหน้าตาเดียวกับ index.html ที่เปิด **ตัวขุดทางการของพูล** (Qubic.li / Jetski) ให้ โดยคุณวางแค่ **Qubic ID 60 ตัว** (ที่อยู่สาธารณะ) เลือกจำนวนเทรด แล้วกด START
**ห้ามใส่ Seed 55 ตัว** – แอปนี้ไม่ต้องใช้และบล็อกถ้าวาง Seed มา

## ขั้นตอน
1. สร้างวอเล็ตที่ wallet.qubic.org เก็บ Seed ไว้ออฟไลน์ ใช้เฉพาะ Qubic ID 60 ตัว
2. ดาวน์โหลดตัวขุดจากเว็บทางการของพูลเอง (ห้ามโหลดจากที่อื่น) แล้ววางไว้
   - Qubic.li → `miners/qubicli/qli-Client.exe` (ต้องติดตั้ง Microsoft VC++ Redistributable)
   - Jetski → โหลด `qubjetski-Windows-v4.5.zip` จากลิงก์ในหน้า https://qubic.jetskipool.ai/get-started แตกไฟล์ไว้ใน `miners/jetski/` (ต้องมี `qubjetski-Miner.exe`) ค่าเริ่มต้นใน `pools.json` ใช้แฟล็กของเวอร์ชัน Linux (`-wallet {ID} -workername SUOMSIANG -cpu -threads {THREADS} -pplns`) ซึ่งยังไม่ยืนยันกับเวอร์ชัน Windows ให้ลองรัน `qubjetski-Miner.exe -help` ใน cmd ก่อน ถ้าไม่รองรับให้เปิดตัวขุดเอง
3. ดับเบิลคลิก `SUOMSIANG_MINER.exe` จะเปิดเบราว์เซอร์ขึ้นมา (ทำงานเฉพาะในเครื่อง 127.0.0.1)
4. เลือกพูล วาง Qubic ID เลือกเทรด กด START (ปิดหน้าเว็บ = หยุดตัวขุด)

## หมายเหตุ
- Qubic.li: แอปส่งค่า `QubicAddress`, `Trainer:CpuThreads`, `Alias` ให้ตัวขุด และ `AccessToken` ถ้าคุณใส่ (ไม่บังคับ) ชื่อพารามิเตอร์อิงจากเอกสารของ qli-Client ถ้าเวอร์ชันของคุณต่างออกไป ให้ดูบรรทัดแรกในช่องล็อก
- ผลตอบแทนขึ้นกับพูล ฮาร์ดแวร์ ค่าไฟ และราคา QUBIC ไม่รับประกันกำไร
- โฟลเดอร์ `reference/` คือตัวขุดอ้างอิงที่คอมไพล์จากซอร์ส Qiner ต้นฉบับ (ต้องมีโหนดและ QU เอง ไม่เหมาะกับการขุดทั่วไป)
- Anti-Military License ดู `LICENCE` และ `NOTICE.md`
