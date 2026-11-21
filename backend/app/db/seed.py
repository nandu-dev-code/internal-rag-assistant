import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.db.session import SessionLocal
from app.models.entities import User, Role, UserRole, Department, RoleName
from app.core.security import hash_password

def bootstrap_defaults():
    db = SessionLocal()
    try:
        # 1. Create Roles
        roles_to_create = [
            (RoleName.ADMIN.value, "System Administrator with full access"),
            (RoleName.EMPLOYEE.value, "Standard employee with Q&A privileges"),
            (RoleName.DEPARTMENT_MANAGER.value, "Department Manager with document management rights"),
            (RoleName.REVIEWER.value, "Designated Document Reviewer")
        ]
        created_roles = {}
        for role_name, desc in roles_to_create:
            r = db.query(Role).filter(Role.name == role_name).first()
            if not r:
                r = Role(name=role_name, description=desc)
                db.add(r)
                db.flush()
            created_roles[role_name] = r

        # 2. Create Default Departments
        depts_to_create = ["Engineering", "Human Resources", "Legal", "Finance"]
        created_depts = {}
        for d_name in depts_to_create:
            d = db.query(Department).filter(Department.name == d_name).first()
            if not d:
                d = Department(name=d_name, description=f"{d_name} Department")
                db.add(d)
                db.flush()
            created_depts[d_name] = d

        # 3. Create Bootstrap Users if not present
        # Admin
        admin = db.query(User).filter(User.email == "admin@company.internal").first()
        if not admin:
            admin = User(
                email="admin@company.internal",
                hashed_password=hash_password("AdminSecurePass123!"),
                full_name="Executive Administrator",
                is_active=True,
                department_id=created_depts["Engineering"].id
            )
            db.add(admin)
            db.flush()
            db.add(UserRole(user_id=admin.id, role_id=created_roles[RoleName.ADMIN.value].id))

        # HR Manager
        hr_mgr = db.query(User).filter(User.email == "hrmanager@company.internal").first()
        if not hr_mgr:
            hr_mgr = User(
                email="hrmanager@company.internal",
                hashed_password=hash_password("ManagerSecure123!"),
                full_name="HR Dept Manager",
                is_active=True,
                department_id=created_depts["Human Resources"].id
            )
            db.add(hr_mgr)
            db.flush()
            db.add(UserRole(user_id=hr_mgr.id, role_id=created_roles[RoleName.DEPARTMENT_MANAGER.value].id))
            db.add(UserRole(user_id=hr_mgr.id, role_id=created_roles[RoleName.EMPLOYEE.value].id))

        # Reviewer
        reviewer = db.query(User).filter(User.email == "reviewer@company.internal").first()
        if not reviewer:
            reviewer = User(
                email="reviewer@company.internal",
                hashed_password=hash_password("ReviewerPass123!"),
                full_name="Compliance Reviewer",
                is_active=True,
                department_id=created_depts["Legal"].id
            )
            db.add(reviewer)
            db.flush()
            db.add(UserRole(user_id=reviewer.id, role_id=created_roles[RoleName.REVIEWER.value].id))
            db.add(UserRole(user_id=reviewer.id, role_id=created_roles[RoleName.EMPLOYEE.value].id))

        # Standard Employee
        emp = db.query(User).filter(User.email == "employee@company.internal").first()
        if not emp:
            emp = User(
                email="employee@company.internal",
                hashed_password=hash_password("EmployeePass123!"),
                full_name="Standard Employee (Eng)",
                is_active=True,
                department_id=created_depts["Engineering"].id
            )
            db.add(emp)
            db.flush()
            db.add(UserRole(user_id=emp.id, role_id=created_roles[RoleName.EMPLOYEE.value].id))

        db.commit()
        print("Bootstrap complete: roles, departments, and seed users verified.")
    finally:
        db.close()

if __name__ == "__main__":
    bootstrap_defaults()
