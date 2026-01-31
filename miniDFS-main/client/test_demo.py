#!/usr/bin/env python3
"""
Demo script to test the miniDFS functionality
"""
import time
import threading
from client.df_client import ClientSession

def test_basic_operations():
    """Test basic file operations"""
    print("=== Testing Basic File Operations ===")
    client = ClientSession()
    
    # Test exclusive lock and write
    print("1. Acquiring exclusive lock for 'test.txt'...")
    result = client.acquire_lock("test.txt", "exclusive")
    print(f"   Result: {result}")
    
    print("2. Writing content to 'test.txt'...")
    result = client.write("test.txt", "Hello, miniDFS!")
    print(f"   Result: {result}")
    
    print("3. Releasing exclusive lock...")
    result = client.release_lock("test.txt")
    print(f"   Result: {result}")
    
    # Test shared lock and read
    print("4. Acquiring shared lock for 'test.txt'...")
    result = client.acquire_lock("test.txt", "shared")
    print(f"   Result: {result}")
    
    print("5. Reading content from 'test.txt'...")
    result = client.read("test.txt")
    print(f"   Result: {result}")
    
    print("6. Releasing shared lock...")
    result = client.release_lock("test.txt")
    print(f"   Result: {result}")

def test_concurrent_access():
    """Test concurrent access with multiple clients"""
    print("\n=== Testing Concurrent Access ===")
    
    def client_worker(client_id, filename):
        client = ClientSession()
        print(f"Client {client_id}: Acquiring shared lock for {filename}")
        result = client.acquire_lock(filename, "shared")
        print(f"Client {client_id}: {result}")
        
        time.sleep(1)  # Simulate work
        
        print(f"Client {client_id}: Reading {filename}")
        result = client.read(filename)
        print(f"Client {client_id}: {result}")
        
        print(f"Client {client_id}: Releasing lock")
        result = client.release_lock(filename)
        print(f"Client {client_id}: {result}")
    
    # Create multiple threads to simulate concurrent clients
    threads = []
    for i in range(3):
        thread = threading.Thread(target=client_worker, args=(i+1, "test.txt"))
        threads.append(thread)
        thread.start()
    
    # Wait for all threads to complete
    for thread in threads:
        thread.join()

def test_lock_conflicts():
    """Test lock conflict scenarios"""
    print("\n=== Testing Lock Conflicts ===")
    
    client1 = ClientSession()
    client2 = ClientSession()
    
    # Client 1 gets exclusive lock
    print("Client 1: Acquiring exclusive lock...")
    result = client1.acquire_lock("conflict.txt", "exclusive")
    print(f"Client 1: {result}")
    
    # Client 2 tries to get exclusive lock (should fail)
    print("Client 2: Trying to acquire exclusive lock...")
    result = client2.acquire_lock("conflict.txt", "exclusive")
    print(f"Client 2: {result}")
    
    # Client 2 tries to get shared lock (should fail)
    print("Client 2: Trying to acquire shared lock...")
    result = client2.acquire_lock("conflict.txt", "shared")
    print(f"Client 2: {result}")
    
    # Client 1 releases lock
    print("Client 1: Releasing exclusive lock...")
    result = client1.release_lock("conflict.txt")
    print(f"Client 1: {result}")
    
    # Now Client 2 should be able to get the lock
    print("Client 2: Trying exclusive lock again...")
    result = client2.acquire_lock("conflict.txt", "exclusive")
    print(f"Client 2: {result}")
    
    result = client2.release_lock("conflict.txt")
    print(f"Client 2: Released lock: {result}")

if __name__ == "__main__":
    print("miniDFS Demo - Testing Distributed File System Features")
    print("=" * 60)
    
    try:
        test_basic_operations()
        test_concurrent_access()
        test_lock_conflicts()
        print("\n=== Demo Complete ===")
        print("All tests completed successfully!")
        
    except Exception as e:
        print(f"\nError during demo: {e}")
        print("Make sure the server is running on port 5001")
