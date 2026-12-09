from app.db.base import get_connection
from app.utils.date_utils import format_utc_iso
from app.core.config import settings

SCHEMA = settings.DB_SCHEMA

RFQ_REPLIES_TABLE = f"{SCHEMA}.HIQ_VendorRFQReplies"
RFQ_BID_SUB = f"{SCHEMA}.HIQ_VENDORBIDSUBMISSIONHEADER"

def fetch_vendor_expired_rfqs(vendor_account: str):

    # ========================================================
    # STEP 1 - FETCH LATEST REPLIES
    # ========================================================
    reply_query = f"""
    WITH LatestReply AS (
        SELECT *,
            ROW_NUMBER() OVER (
                PARTITION BY RFQCASEID, VENDORACCOUNT
                ORDER BY ID DESC
            ) RN
        FROM {RFQ_REPLIES_TABLE} WITH (NOLOCK)
        WHERE VENDORACCOUNT = ?
    )

    SELECT
        RFQCASEID,
        RFQID,
        VENDORACCOUNT,
        SUBMISSIONSTATUS,
        DRAFTLINECOUNT,
        CONFIRMEDLINECOUNT,
        ID
    FROM LatestReply
    WHERE RN = 1
    """

    # reply_query = f"""  
    # WITH LatestReply AS (
    #     SELECT *,
    #         ROW_NUMBER() OVER (
    #             PARTITION BY RFQCASEID, VENDORACCOUNT
    #             ORDER BY ID DESC
    #         ) RN
    #     FROM {RFQ_REPLIES_TABLE} WITH (NOLOCK)
    #     WHERE VENDORACCOUNT = ?
    # ),
    # LatestHeader AS (
    #     SELECT *,
    #         ROW_NUMBER() OVER (
    #             PARTITION BY RFQID, VENDORACCOUNT
    #             ORDER BY ID DESC
    #         ) RN
    #     FROM {RFQ_BID_SUB} WITH (NOLOCK)
    #     WHERE VENDORACCOUNT = ?
    # )

    # SELECT
    #     R.RFQCASEID,
    #     R.RFQID,
    #     R.VENDORACCOUNT,
    #     R.SUBMISSIONSTATUS,
    #     R.DRAFTLINECOUNT,
    #     R.CONFIRMEDLINECOUNT,
    #     R.ID,
    #     H.STATUS AS BIDHEADERSTATUS

    # FROM LatestReply R

    # LEFT JOIN LatestHeader H
    #     ON H.RFQID = R.RFQID
    # AND H.VENDORACCOUNT = R.VENDORACCOUNT
    # AND H.RN = 1

    # WHERE R.RN = 1
    # """

    # # reply_query = f"""
    # #     SELECT
    # #         RFQCASEID,
    # #         RFQID,
    # #         VENDORACCOUNT,
    # #         SUBMISSIONSTATUS,
    # #         DRAFTLINECOUNT,
    # #         ID
    # #     FROM (
    # #         SELECT *,
    # #             ROW_NUMBER() OVER (
    # #                 PARTITION BY RFQCASEID, VENDORACCOUNT
    # #                 ORDER BY ID DESC
    # #             ) AS RN
    # #         FROM {RFQ_REPLIES_TABLE} WITH (NOLOCK)
    # #         WHERE VENDORACCOUNT = ?
    # #     ) X
    # #     WHERE RN = 1
    # """

    with get_connection() as conn:

        cursor = conn.cursor()
    #     cursor.execute(
    #     reply_query,
    #     (vendor_account, vendor_account)
    # )
        # cursor.execute(
        #     reply_query,
        #     vendor_account
        # )
        cursor.execute(reply_query, vendor_account)

        reply_rows = cursor.fetchall()

        reply_columns = [
            c[0]
            for c in cursor.description
        ]

        reply_data = [
            dict(zip(reply_columns, r))
            for r in reply_rows
        ]

    reply_map = {
        (
            r["RFQCASEID"],
            r["VENDORACCOUNT"]
        ): r
        for r in reply_data
    }

    # ========================================================
    # STEP 2 - FETCH EXPIRED RFQS
    # ========================================================
    d365_query = f"""
        SELECT
            C.RFQCASEID,
            T.RFQID,
            T.VENDACCOUNT,
            C.NAME AS RFQNAME,
            C.EXPIRYDATETIME,
            C.DELIVERYDATE,
            PT.DESCRIPTION AS PAYMENT_TERM,
            PM.NAME AS PAYMENT_MODE,
            DM.TXT AS DELIVERY_MODE,
            DT.TXT AS DELIVERY_TERM

        FROM {SCHEMA}.D365_PURCHRFQCASETABLE C WITH (NOLOCK)

        INNER JOIN {SCHEMA}.D365_PURCHRFQTABLE T WITH (NOLOCK)
            ON T.RFQCASEID = C.RFQCASEID
            AND T.VENDACCOUNT = ?

        LEFT JOIN {SCHEMA}.D365_PAYMTERM PT WITH (NOLOCK)
            ON C.PAYMENT = PT.PAYMTERMID

        LEFT JOIN {SCHEMA}.D365_PAYMMODETABLE PM WITH (NOLOCK)
            ON C.PAYMMODE = PM.PAYMMODE

        LEFT JOIN {SCHEMA}.D365_DLVMODE DM WITH (NOLOCK)
            ON C.DLVMODE = DM.CODE

        LEFT JOIN {SCHEMA}.D365_DLVTERM DT WITH (NOLOCK)
            ON C.DLVTERM = DT.CODE

        WHERE
            CAST(
                DATEADD(
                    MINUTE,
                    330,
                    C.EXPIRYDATETIME
                ) AS DATE
            ) < CAST(GETDATE() AS DATE)

        AND EXISTS (
            SELECT 1
            FROM {SCHEMA}.D365_PURCHRFQCASELINE CL WITH (NOLOCK)

            INNER JOIN {SCHEMA}.D365_PDSAPPROVEDVENDORLIST AVL WITH (NOLOCK)
                ON AVL.ITEMID = CL.ITEMID
                AND AVL.PDSAPPROVEDVENDOR = T.VENDACCOUNT
                AND AVL.VALIDFROM <= GETUTCDATE()
                AND AVL.VALIDTO >= GETUTCDATE()

            WHERE CL.RFQCASEID = C.RFQCASEID
        )

        ORDER BY C.EXPIRYDATETIME DESC
    """

    with get_connection() as conn:

        cursor = conn.cursor()

        cursor.execute(
            d365_query,
            vendor_account
        )

        columns = [
            c[0]
            for c in cursor.description
        ]

        rows = cursor.fetchall()

    # ========================================================
    # STEP 3 - FILTER LOGIC
    # ========================================================
    result = []

    for row in rows:

        data = dict(zip(columns, row))

        rfq_caseid = data["RFQCASEID"]

        vend_account = data["VENDACCOUNT"]

        latest_reply = reply_map.get(
            (rfq_caseid, vend_account)
        )

        # ----------------------------------------------------
        # NOT OPENED
        # ----------------------------------------------------
       

        if not latest_reply:

            status = "Not Opened"
            include_record = True

        # ----------------------------------------------------
        # DRAFTED (PARTIAL OR FULL DRAFT)
        # ----------------------------------------------------
        # elif (
        #     latest_reply["SUBMISSIONSTATUS"] == 1
        #     and (latest_reply["DRAFTLINECOUNT"] or 0) > 0
        #     and latest_reply.get("BIDHEADERSTATUS") == 2
        # ):
        elif (
            latest_reply["SUBMISSIONSTATUS"] == 1
            and (latest_reply["DRAFTLINECOUNT"] or 0) > 0
        ):
            status = "Drafted"
            include_record = True
        # elif (
        #     latest_reply["SUBMISSIONSTATUS"] == 1
        #     and (latest_reply["DRAFTLINECOUNT"] or 0) > 0
        #     and latest_reply.get("BIDHEADERSTATUS") == 2
        # ):

        #     status = "Drafted"
        #     include_record = True

        else:

            include_record = False



        if not include_record:
            continue

        result.append({

            "rfq_caseid":
                data["RFQCASEID"],

            "rfq_id":
                data["RFQID"],

            "expiry_date":
                format_utc_iso(
                    data["EXPIRYDATETIME"]
                ),

            "delivery_date":
                format_utc_iso(
                    data["DELIVERYDATE"]
                ),

            "payment_term":
                data["PAYMENT_TERM"],

            "payment_mode":
                data["PAYMENT_MODE"],

            "delivery_mode":
                data["DELIVERY_MODE"],

            "delivery_term":
                data["DELIVERY_TERM"],

            "status":
                status
        })

    return result




# from app.db.base import get_connection
# from app.utils.date_utils import format_utc_iso
# from app.core.config import settings

# SCHEMA = settings.DB_SCHEMA

# RFQ_REPLIES_TABLE = f"{SCHEMA}.HIQ_VendorRFQReplies"
# RFQ_BID_SUB = f"{SCHEMA}.HIQ_VENDORBIDSUBMISSIONHEADER"

# def fetch_vendor_expired_rfqs(vendor_account: str):

#     # ========================================================
#     # STEP 1 - FETCH LATEST REPLIES
#     # ========================================================


#     reply_query = f"""  
#     WITH LatestReply AS (
#         SELECT *,
#             ROW_NUMBER() OVER (
#                 PARTITION BY RFQCASEID, VENDORACCOUNT
#                 ORDER BY ID DESC
#             ) RN
#         FROM {RFQ_REPLIES_TABLE} WITH (NOLOCK)
#         WHERE VENDORACCOUNT = ?
#     ),
#     LatestHeader AS (
#         SELECT *,
#             ROW_NUMBER() OVER (
#                 PARTITION BY RFQID, VENDORACCOUNT
#                 ORDER BY ID DESC
#             ) RN
#         FROM {RFQ_BID_SUB} WITH (NOLOCK)
#         WHERE VENDORACCOUNT = ?
#     )

#     SELECT
#         R.RFQCASEID,
#         R.RFQID,
#         R.VENDORACCOUNT,
#         R.SUBMISSIONSTATUS,
#         R.DRAFTLINECOUNT,
#         R.CONFIRMEDLINECOUNT,
#         R.ID,
#         H.STATUS AS BIDHEADERSTATUS

#     FROM LatestReply R

#     LEFT JOIN LatestHeader H
#         ON H.RFQID = R.RFQID
#     AND H.VENDORACCOUNT = R.VENDORACCOUNT
#     AND H.RN = 1

#     WHERE R.RN = 1
#     """

#     # reply_query = f"""
#     #     SELECT
#     #         RFQCASEID,
#     #         RFQID,
#     #         VENDORACCOUNT,
#     #         SUBMISSIONSTATUS,
#     #         DRAFTLINECOUNT,
#     #         ID
#     #     FROM (
#     #         SELECT *,
#     #             ROW_NUMBER() OVER (
#     #                 PARTITION BY RFQCASEID, VENDORACCOUNT
#     #                 ORDER BY ID DESC
#     #             ) AS RN
#     #         FROM {RFQ_REPLIES_TABLE} WITH (NOLOCK)
#     #         WHERE VENDORACCOUNT = ?
#     #     ) X
#     #     WHERE RN = 1
#     # """

#     with get_connection() as conn:

#         cursor = conn.cursor()
#         cursor.execute(
#         reply_query,
#         (vendor_account, vendor_account)
#     )
#         # cursor.execute(
#         #     reply_query,
#         #     vendor_account
#         # )

#         reply_rows = cursor.fetchall()

#         reply_columns = [
#             c[0]
#             for c in cursor.description
#         ]

#         reply_data = [
#             dict(zip(reply_columns, r))
#             for r in reply_rows
#         ]

#     reply_map = {
#         (
#             r["RFQCASEID"],
#             r["VENDORACCOUNT"]
#         ): r
#         for r in reply_data
#     }

#     # ========================================================
#     # STEP 2 - FETCH EXPIRED RFQS
#     # ========================================================
#     d365_query = f"""
#         SELECT
#             C.RFQCASEID,
#             T.RFQID,
#             T.VENDACCOUNT,
#             C.NAME AS RFQNAME,
#             C.EXPIRYDATETIME,
#             C.DELIVERYDATE,
#             PT.DESCRIPTION AS PAYMENT_TERM,
#             PM.NAME AS PAYMENT_MODE,
#             DM.TXT AS DELIVERY_MODE,
#             DT.TXT AS DELIVERY_TERM

#         FROM {SCHEMA}.D365_PURCHRFQCASETABLE C WITH (NOLOCK)

#         INNER JOIN {SCHEMA}.D365_PURCHRFQTABLE T WITH (NOLOCK)
#             ON T.RFQCASEID = C.RFQCASEID
#             AND T.VENDACCOUNT = ?

#         LEFT JOIN {SCHEMA}.D365_PAYMTERM PT WITH (NOLOCK)
#             ON C.PAYMENT = PT.PAYMTERMID

#         LEFT JOIN {SCHEMA}.D365_PAYMMODETABLE PM WITH (NOLOCK)
#             ON C.PAYMMODE = PM.PAYMMODE

#         LEFT JOIN {SCHEMA}.D365_DLVMODE DM WITH (NOLOCK)
#             ON C.DLVMODE = DM.CODE

#         LEFT JOIN {SCHEMA}.D365_DLVTERM DT WITH (NOLOCK)
#             ON C.DLVTERM = DT.CODE

#         WHERE
#             CAST(
#                 DATEADD(
#                     MINUTE,
#                     330,
#                     C.EXPIRYDATETIME
#                 ) AS DATE
#             ) <= CAST(GETDATE() AS DATE)

#         AND EXISTS (
#             SELECT 1
#             FROM {SCHEMA}.D365_PURCHRFQCASELINE CL WITH (NOLOCK)

#             INNER JOIN {SCHEMA}.D365_PDSAPPROVEDVENDORLIST AVL WITH (NOLOCK)
#                 ON AVL.ITEMID = CL.ITEMID
#                 AND AVL.PDSAPPROVEDVENDOR = T.VENDACCOUNT
#                 AND AVL.VALIDFROM <= GETUTCDATE()
#                 AND AVL.VALIDTO >= GETUTCDATE()

#             WHERE CL.RFQCASEID = C.RFQCASEID
#         )

#         ORDER BY C.EXPIRYDATETIME DESC
#     """

#     with get_connection() as conn:

#         cursor = conn.cursor()

#         cursor.execute(
#             d365_query,
#             vendor_account
#         )

#         columns = [
#             c[0]
#             for c in cursor.description
#         ]

#         rows = cursor.fetchall()

#     # ========================================================
#     # STEP 3 - FILTER LOGIC
#     # ========================================================
#     result = []

#     for row in rows:

#         data = dict(zip(columns, row))

#         rfq_caseid = data["RFQCASEID"]

#         vend_account = data["VENDACCOUNT"]

#         latest_reply = reply_map.get(
#             (rfq_caseid, vend_account)
#         )

#         # ----------------------------------------------------
#         # NOT OPENED
#         # ----------------------------------------------------
       

#         if not latest_reply:

#             status = "Not Opened"
#             include_record = True

#         # ----------------------------------------------------
#         # DRAFTED (PARTIAL OR FULL DRAFT)
#         # ----------------------------------------------------
#         elif (
#             latest_reply["SUBMISSIONSTATUS"] == 1
#             and (latest_reply["DRAFTLINECOUNT"] or 0) > 0
#             and latest_reply.get("BIDHEADERSTATUS") == 2
#         ):

#             status = "Drafted"
#             include_record = True

#         else:

#             include_record = False



#         if not include_record:
#             continue

#         result.append({

#             "rfq_caseid":
#                 data["RFQCASEID"],

#             "rfq_id":
#                 data["RFQID"],

#             "expiry_date":
#                 format_utc_iso(
#                     data["EXPIRYDATETIME"]
#                 ),

#             "delivery_date":
#                 format_utc_iso(
#                     data["DELIVERYDATE"]
#                 ),

#             "payment_term":
#                 data["PAYMENT_TERM"],

#             "payment_mode":
#                 data["PAYMENT_MODE"],

#             "delivery_mode":
#                 data["DELIVERY_MODE"],

#             "delivery_term":
#                 data["DELIVERY_TERM"],

#             "status":
#                 status
#         })

#     return result
