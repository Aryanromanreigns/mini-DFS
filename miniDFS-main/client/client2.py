#!/usr/bin/env python3
"""
Second client for miniDFS - demonstrates concurrent access
"""
import time
import random
from client.df_client import ClientSession

def client2_workflow():
    """Client 2 workflow - demonstrates concurrent file operations"""
    print("=== Client 2 Starting ===")
    client = ClientSession()
    
    # Wait a bit to let other clients start
    time.sleep(2)
    
    # Try to read a file that might be created by another client
    print("Client 2: Attempting to read 'shared_file.txt'...")
    result = client.acquire_lock("shared_file.txt", "shared")
    print(f"Client 2: Lock result: {result}")
    
    if result["status"] == "ok":
        read_result = client.read("shared_file.txt")
        print(f"Client 2: Read result: {read_result}")
        client.release_lock("shared_file.txt")
        print("Client 2: Released shared lock")
    
    # Try to create a new file
    print("Client 2: Creating 'client2_file.txt'...")
    result = client.acquire_lock("client2_file.txt", "exclusive")
    print(f"Client 2: Exclusive lock result: {result}")
    
    if result["status"] == "ok":
        content = f"Hello from Client 2!\nCreated at: {time.strftime('%Y-%m-%d %H:%M:%S')}\nRandom number: {random.randint(1, 1000)}"
        write_result = client.write("client2_file.txt", content)
        print(f"Client 2: Write result: {write_result}")
        client.release_lock("client2_file.txt")
        print("Client 2: Released exclusive lock")
    
    # Try to read the file we just created
    print("Client 2: Reading back 'client2_file.txt'...")
    result = client.acquire_lock("client2_file.txt", "shared")
    print(f"Client 2: Shared lock result: {result}")
    
    if result["status"] == "ok":
        read_result = client.read("client2_file.txt")
        print(f"Client 2: Read back result: {read_result}")
        client.release_lock("client2_file.txt")
        print("Client 2: Released shared lock")
    
    print("=== Client 2 Finished ===")

if __name__ == "__main__":
    client2_workflow()
