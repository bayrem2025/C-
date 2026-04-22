"""Unit tests for data model field defaults — Requirements 6.4."""

from freelance_agent.models import NOT_AVAILABLE, Owner, Project


class TestOwnerDefaults:
    def test_name_default(self):
        owner = Owner()
        assert owner.name == NOT_AVAILABLE

    def test_company_default(self):
        owner = Owner()
        assert owner.company == NOT_AVAILABLE

    def test_profile_url_default(self):
        owner = Owner()
        assert owner.profile_url == NOT_AVAILABLE

    def test_contact_default(self):
        owner = Owner()
        assert owner.contact == NOT_AVAILABLE


class TestProjectDefaults:
    def test_posted_date_default(self):
        project = Project(id="1", title="T", description="D", platform="Upwork", url="http://x.com")
        assert project.posted_date == NOT_AVAILABLE

    def test_budget_default(self):
        project = Project(id="1", title="T", description="D", platform="Upwork", url="http://x.com")
        assert project.budget == NOT_AVAILABLE

    def test_owner_default_is_owner_instance(self):
        project = Project(id="1", title="T", description="D", platform="Upwork", url="http://x.com")
        assert isinstance(project.owner, Owner)

    def test_owner_default_fields_are_not_available(self):
        project = Project(id="1", title="T", description="D", platform="Upwork", url="http://x.com")
        assert project.owner.name == NOT_AVAILABLE
        assert project.owner.company == NOT_AVAILABLE
        assert project.owner.profile_url == NOT_AVAILABLE
        assert project.owner.contact == NOT_AVAILABLE

    def test_relevance_score_default(self):
        project = Project(id="1", title="T", description="D", platform="Upwork", url="http://x.com")
        assert project.relevance_score == 0.0
