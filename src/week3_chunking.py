chunks = [
    "Customers can open a savings account by submitting Aadhaar Card, PAN Card, passport-size photographs, and address proof.",
    "Fixed Deposit accounts provide higher interest rates than savings accounts. Interest rate depends on the tenure selected.",
    "Personal loans are available for salaried and self-employed customers. Customers must submit identity proof, address proof, income proof, and bank statements.",
    "Credit cards provide cashback, reward points, EMI facilities, airport lounge access, and secure online payments.",
    "Internet banking allows customers to transfer money, check account balance, pay utility bills, and download account statements."
]

print("Number of Chunks:", len(chunks))

for i, chunk in enumerate(chunks, start=1):
    print(f"\nChunk {i}:")
    print(chunk)