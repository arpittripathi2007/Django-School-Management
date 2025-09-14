from django.db import IntegrityError
from django.contrib.auth.models import Group  # Import the standard Group model
from django_school_management.accounts.constants import (
    ProfileApprovalStatusEnum,
    AccountTypesEnum,
)
from django_school_management.accounts.models import (
    CommonUserProfile,
    CustomGroup, # You might not need this.
)
from django_school_management.accounts.request_context import (
    RequestUserContext,
)


def create_profile_for_approved_account(user):
    if user.approval_status == ProfileApprovalStatusEnum.approved.value:
        try:
            profile, created = CommonUserProfile.objects.get_or_create(user=user)
            if not created:
                print(f"CommonUserProfile already exists for user: {user.id}")
        except IntegrityError as e:
            print(
                f"IntegrityError: CommonUserProfile already exists for user:"
                f" {user.id}. Error Details: {e}"
            )
            profile = CommonUserProfile.objects.get(user=user)
            return profile, False
        return profile, created
    return None, None


def handle_superuser_creation(user):
    create_profile_for_approved_account(user)
    user.approval_status = ProfileApprovalStatusEnum.approved.value
    user.requested_role = AccountTypesEnum.admin.value
    user.save()


def assign_role_based_groups(user):
    already_assigned_to_group = user.groups.filter(
        name=user.requested_role
    ).exists()
    if (
        user.approval_status == ProfileApprovalStatusEnum.approved.value
        and not already_assigned_to_group
    ):
        group_creator = RequestUserContext.get_current_user()
        try:
            group, created = Group.objects.get_or_create(  # Use the standard Group
                name=user.requested_role,
            )
            if created:
                user.groups.add(group)
        except IntegrityError:
            print(
                f"Group '{user.requested_role}' already exists.  Adding user to existing group."
            )
            group = Group.objects.get(name=user.requested_role)
            user.groups.add(group)
        except Group.DoesNotExist: # added this
            print(
                f"Group '{user.requested_role}' does not exist.  Cannot add user to group."
            )