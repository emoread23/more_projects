"""Admin tools for managing the bot (CLI utility)"""

import asyncio
import sys
from database import db


async def add_approved_username(username: str):
    """Add approved username for invitations"""
    success = await db.add_approved_username(username, 0)  # 0 = CLI admin
    if success:
        print(f"✅ Username '{username}' added to approved list")
    else:
        print(f"❌ Username '{username}' already exists or error occurred")


async def remove_approved_username(username: str):
    """Remove approved username"""
    success = await db.remove_approved_username(username)
    if success:
        print(f"✅ Username '{username}' removed from approved list")
    else:
        print(f"❌ Error removing username '{username}'")


async def list_approved_usernames():
    """List all approved usernames"""
    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute('SELECT username, created_at FROM approved_usernames ORDER BY created_at DESC') as cursor:
            rows = await cursor.fetchall()
            if rows:
                print("\n📋 Approved Usernames:")
                print("-" * 50)
                for row in rows:
                    print(f"  • {row[0]} (Added: {row[1]})")
                print("-" * 50)
                print(f"Total: {len(rows)}")
            else:
                print("No approved usernames found")


async def list_users():
    """List all users"""
    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute('''
            SELECT user_id, username, telegram_id, balance, valid_sessions, status, created_at 
            FROM users 
            ORDER BY created_at DESC
        ''') as cursor:
            rows = await cursor.fetchall()
            if rows:
                print("\n👥 Users:")
                print("-" * 100)
                print(f"{'ID':<8} {'Username':<20} {'TG ID':<15} {'Balance':<12} {'Valid':<8} {'Status':<12} {'Created'}")
                print("-" * 100)
                for row in rows:
                    print(f"{row[0]:<8} {row[1]:<20} {row[2]:<15} ${row[3]:<11.2f} {row[4]:<8} {row[5]:<12} {row[6]}")
                print("-" * 100)
                print(f"Total users: {len(rows)}")
            else:
                print("No users found")


async def add_balance(username: str, amount: float):
    """Add balance to user (for testing)"""
    user = await db.get_user_by_username(username)
    if not user:
        print(f"❌ User '{username}' not found")
        return
    
    success = await db.update_user_balance(user['user_id'], amount, 'add')
    if success:
        new_user = await db.get_user_by_username(username)
        print(f"✅ Added ${amount} to {username}. New balance: ${new_user['balance']:.2f}")
    else:
        print(f"❌ Error adding balance")


async def simulate_session_check(username: str, valid: int, invalid: int):
    """Simulate session check results (for testing)"""
    user = await db.get_user_by_username(username)
    if not user:
        print(f"❌ User '{username}' not found")
        return
    
    # Calculate payout
    price_per_session = 2.5  # Average price
    payout = valid * price_per_session
    
    # Update user stats
    success = await db.update_user_stats(user['user_id'], valid, invalid, payout)
    if success:
        # Add balance
        await db.update_user_balance(user['user_id'], payout, 'add')
        print(f"✅ Session check simulated for {username}:")
        print(f"   Valid: {valid}, Invalid: {invalid}")
        print(f"   Payout: ${payout:.2f}")
        
        new_user = await db.get_user_by_username(username)
        print(f"   New balance: ${new_user['balance']:.2f}")
        print(f"   Total valid sessions: {new_user['valid_sessions']}")
        print(f"   Status: {new_user['status']}")
    else:
        print(f"❌ Error updating stats")


async def show_menu():
    """Show admin menu"""
    print("\n" + "="*60)
    print("🔧 Admin Tools - Session Collection Bot")
    print("="*60)
    print("\n1. Add approved username")
    print("2. Remove approved username")
    print("3. List approved usernames")
    print("4. List all users")
    print("5. Add balance to user (testing)")
    print("6. Simulate session check (testing)")
    print("0. Exit")
    print()


async def main():
    """Main CLI function"""
    # Initialize database
    await db.init_db()
    
    while True:
        await show_menu()
        choice = input("Select option: ").strip()
        
        if choice == "1":
            username = input("Enter username to approve: ").strip()
            if username:
                await add_approved_username(username)
        
        elif choice == "2":
            username = input("Enter username to remove: ").strip()
            if username:
                await remove_approved_username(username)
        
        elif choice == "3":
            await list_approved_usernames()
        
        elif choice == "4":
            await list_users()
        
        elif choice == "5":
            username = input("Enter username: ").strip()
            amount = input("Enter amount: ").strip()
            try:
                amount = float(amount)
                await add_balance(username, amount)
            except ValueError:
                print("❌ Invalid amount")
        
        elif choice == "6":
            username = input("Enter username: ").strip()
            valid = input("Enter valid sessions count: ").strip()
            invalid = input("Enter invalid sessions count: ").strip()
            try:
                valid = int(valid)
                invalid = int(invalid)
                await simulate_session_check(username, valid, invalid)
            except ValueError:
                print("❌ Invalid input")
        
        elif choice == "0":
            print("\n👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid option")
        
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!")
        sys.exit(0)

