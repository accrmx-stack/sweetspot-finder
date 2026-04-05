from fyers_apiv3 import fyersModel

# Read token
token = open(r"D:\FYERS API\access_token.txt").read().strip()
client_id = "CTEXIAQDHG-100"

print(f"Token start: {token[:40]}")
print(f"Client ID: {client_id}")
print()

# Test 1: token only
print("Test 1: token only...")
f = fyersModel.FyersModel(client_id=client_id, token=token, is_async=False, log_path="")
r = f.get_profile()
print(f"Result: {r}")
print()

# Test 2: clientid:token
print("Test 2: clientid:token...")
full = client_id + ":" + token
f2 = fyersModel.FyersModel(client_id=client_id, token=full, is_async=False, log_path="")
r2 = f2.get_profile()
print(f"Result: {r2}")