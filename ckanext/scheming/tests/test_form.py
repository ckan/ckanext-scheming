import json
import re

import pytest
from bs4 import BeautifulSoup

from ckan.plugins.toolkit import check_ckan_version, h

from ckan.tests.factories import Dataset
from ckan.tests.helpers import call_action


@pytest.fixture
def sysadmin_env():
    try:
        from ckan.tests.factories import SysadminWithToken
        user = SysadminWithToken()
        return {'Authorization': user['token']}
    except ImportError:
        # ckan <= 2.9
        from ckan.tests.factories import Sysadmin
        user = Sysadmin()
        return {"REMOTE_USER": user["name"].encode("ascii")}


def _get_package_new_page(app, env, type_='test-schema'):
    if check_ckan_version(min_version="2.10.0"):
        return app.get(url="/{0}/new".format(type_), headers=env)
    else:
        return app.get(url="/{0}/new".format(type_), extra_environ=env)


def _get_package_update_page(app, id, env):

    if check_ckan_version(min_version="2.10.0"):
        return app.get(url="/test-schema/edit/{}".format(id), headers=env)
    else:
        return app.get(url="/test-schema/edit/{}".format(id), extra_environ=env)


def _get_resource_new_page(app, id, env):
    url = '/dataset/{}/resource/new'.format(id)

    if check_ckan_version(min_version="2.10.0"):
        return app.get(url, headers=env)
    else:
        return app.get(url, extra_environ=env)


def _get_resource_update_page(app, id, resource_id, env):
    url = '/dataset/{}/resource/{}/edit'.format(id, resource_id)

    if check_ckan_version(min_version="2.10.0"):
        return app.get(url, headers=env)
    else:
        return app.get(url, extra_environ=env)


def _get_organization_new_page(app, env, type_="organization"):

    if check_ckan_version(min_version="2.10.0"):
        return app.get(url="/{0}/new".format(type_), headers=env)
    else:
        return app.get(url="/{0}/new".format(type_), extra_environ=env)


def _get_group_new_page(app, env, type_="group"):

    if check_ckan_version(min_version="2.10.0"):
        return app.get(url="/{0}/new".format(type_), headers=env)
    else:
        return app.get(url="/{0}/new".format(type_), extra_environ=env)


def _get_organization_form(html):
    # FIXME: add an id to this form
    if check_ckan_version(min_version="2.11.0a0"):
        form = BeautifulSoup(html).select("form")[2]
    else:
        form = BeautifulSoup(html).select("form")[1]
    return form


def _get_group_form(html):
    return _get_organization_form(html)


def _post_data(app, url, data, env):
    try:
        if check_ckan_version(min_version="2.11.0a0"):
            return app.post(url, headers=env, data=data, follow_redirects=False)
        else:
            return app.post(
                url, environ_overrides=env, data=data, follow_redirects=False
            )
    except TypeError:
        return app.post(url.encode('ascii'), params=data, extra_environ=sysadmin_env)


@pytest.mark.usefixtures("clean_db")
class TestDatasetFormNew(object):
    def test_dataset_form_includes_custom_fields(self, app, sysadmin_env):
        response = _get_package_new_page(app, sysadmin_env)
        form = BeautifulSoup(response.body).select_one("#dataset-edit")
        assert form.select("input[name=humps]")

    def test_dataset_form_slug_says_dataset(self, app, sysadmin_env):
        """The default prefix shouldn't be /packages?id="""

        response = _get_package_new_page(app, sysadmin_env)
        assert "packages?id=" not in response.body
        assert "/test-schema/" in response.body

    def test_resource_form_includes_custom_fields(self, app, sysadmin_env):
        dataset = Dataset(type="test-schema", name="resource-includes-custom")

        response = _get_resource_new_page(app, dataset["id"], sysadmin_env)

        form = BeautifulSoup(response.body).select_one("#resource-edit")
        assert form.select("input[name=camels_in_photo]")

    def test_dataset_form_includes_licenses(self, app, sysadmin_env):
        """Starting from CKAN v2.9, licenses are not available as template
        variable and we are extendisn
        `DefaultDatasetForm::setup_template_variables` in order to change
        it.
        """
        response = _get_package_new_page(app, sysadmin_env, type_="dataset")
        page = BeautifulSoup(response.body)
        licenses = page.select('#field-license_id option')
        assert licenses


@pytest.mark.usefixtures("clean_db")
class TestOrganizationFormNew(object):
    def test_organization_form_includes_custom_field(self, app, sysadmin_env):

        response = _get_organization_new_page(app, sysadmin_env)

        form = _get_organization_form(response.body)

        # FIXME: generate the form for orgs (this is currently missing)
        assert form.select("input[name=department_id]")

    def test_organization_form_slug_says_organization(self, app, sysadmin_env):
        """The default prefix shouldn't be /packages?id="""

        response = _get_organization_new_page(app, sysadmin_env)
        # Commenting until ckan/ckan#4208 is fixed
        # assert_true('packages?id=' not in response.body)
        assert "/organization/" in response.body


@pytest.mark.usefixtures("clean_db")
class TestGroupFormNew(object):
    def test_group_form_includes_custom_field(self, app, sysadmin_env):

        response = _get_group_new_page(app, sysadmin_env)
        form = _get_organization_form(response.body)

        assert form.select("input[name=bookface]")

    def test_group_form_slug_says_group(self, app, sysadmin_env):
        """The default prefix shouldn't be /packages?id="""

        response = _get_group_new_page(app, sysadmin_env)
        # Commenting until ckan/ckan#4208 is fixed
        # assert_true('packages?id=' not in response.body)
        assert "/group/" in response.body


@pytest.mark.usefixtures("clean_db")
class TestCustomGroupFormNew(object):
    def test_group_form_includes_custom_field(self, app, sysadmin_env):
        response = _get_group_new_page(app, sysadmin_env, "theme")

        form = _get_group_form(response.body)

        assert form.select("input[name=status]")

    def test_group_form_slug_uses_custom_type(self, app, sysadmin_env):

        response = _get_group_new_page(app, sysadmin_env, "theme")

        assert "/theme/" in response.body


@pytest.mark.usefixtures("clean_db")
class TestCustomOrgFormNew(object):
    def test_org_form_includes_custom_field(self, app, sysadmin_env):
        response = _get_organization_new_page(
            app, sysadmin_env, "publisher"
        )

        form = _get_organization_form(response.body)
        assert form.select("input[name=address]")

    def test_org_form_slug_uses_custom_type(self, app, sysadmin_env):
        response = _get_organization_new_page(
            app, sysadmin_env, "publisher"
        )

        assert "/publisher/" in response.body

@pytest.mark.usefixtures("clean_db")
def test_dashed_field_name_create(app, sysadmin_env):
    data = {"save": "", "_ckan_phase": 1}

    data["name"] = "dashed_field_name_1"
    data["title-en"] = "Title"

    url = '/test-schema/new'

    _post_data(app, url, data, sysadmin_env)

    dataset = call_action("package_show", id="dashed_field_name_1")
    assert dataset["title-en"] == "Title"
    

@pytest.mark.usefixtures("clean_db")
class TestJSONDatasetForm(object):
    def test_dataset_form_includes_json_fields(self, app, sysadmin_env):
        response = _get_package_new_page(app, sysadmin_env)
        form = BeautifulSoup(response.body).select("#dataset-edit")[0]
        assert form.select("textarea[name=a_json_field]")

    def test_dataset_form_create(self, app, sysadmin_env):
        data = {"save": "", "_ckan_phase": 1}
        value = {"a": 1, "b": 2}
        json_value = json.dumps(value)

        data["name"] = "json_dataset_1"
        data["a_json_field"] = json_value

        url = '/test-schema/new'

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id="json_dataset_1")
        assert dataset["a_json_field"] == value

    def test_dataset_form_update(self, app, sysadmin_env):
        value = {"a": 1, "b": 2}
        dataset = Dataset(type="test-schema", a_json_field=value)

        response = _get_package_update_page(
            app, dataset["id"], sysadmin_env
        )
        form = BeautifulSoup(response.body).select_one("#dataset-edit")
        assert form.select_one(
            "textarea[name=a_json_field]"
        ).text == json.dumps(value, indent=2)

        value = {"a": 1, "b": 2, "c": 3}
        json_value = json.dumps(value)

        data = {
            "save": "",
            "a_json_field": json_value,
            "name": dataset["name"],
        }

        url = '/dataset/edit/' + dataset["id"]

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id=dataset["id"])

        assert dataset["a_json_field"] == value


@pytest.mark.usefixtures("clean_db")
class TestJSONResourceForm(object):
    def test_resource_form_includes_json_fields(self, app, sysadmin_env):
        dataset = Dataset(type="test-schema")

        response = _get_resource_new_page(app, dataset["id"], sysadmin_env)
        form = BeautifulSoup(response.body).select_one("#resource-edit")
        assert form.select("textarea[name=a_resource_json_field]")

    def test_resource_form_create(self, app, sysadmin_env):
        dataset = Dataset(type="test-schema")

        response = _get_resource_new_page(app, dataset["id"], sysadmin_env)

        url = h.url_for(
            "test-schema_resource.new", id=dataset["id"]
        )
        if not url.startswith('/'):  # ckan < 2.9
            url = '/dataset/new_resource/' + dataset["id"]

        value = {"a": 1, "b": 2}
        json_value = json.dumps(value)

        data = {
            "id": "",
            "save": "",
            "url": "http://example.com/data.csv",
            "a_resource_json_field": json_value,
            "name": dataset["name"],
        }

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id=dataset["id"])

        assert dataset["resources"][0]["a_resource_json_field"] == value

    def test_resource_form_update(self, app, sysadmin_env):
        value = {"a": 1, "b": 2}
        dataset = Dataset(
            type="test-schema",
            resources=[
                {
                    "url": "http://example.com/data.csv",
                    "a_resource_json_field": value,
                }
            ],
        )

        response = _get_resource_update_page(
            app, dataset["id"], dataset["resources"][0]["id"], sysadmin_env
        )
        form = BeautifulSoup(response.body).select_one("#resource-edit")
        assert form.select_one(
            "textarea[name=a_resource_json_field]"
        ).text == json.dumps(value, indent=2)

        url = h.url_for(
            "test-schema_resource.edit",
            id=dataset["id"],
            resource_id=dataset["resources"][0]["id"],
        )
        if not url.startswith('/'):  # ckan < 2.9
            url = '/dataset/{ds}/resource_edit/{rs}'.format(
                ds=dataset["id"],
                rs=dataset["resources"][0]["id"]
            )

        value = {"a": 1, "b": 2, "c": 3}
        json_value = json.dumps(value)

        data = {
            "id": dataset["resources"][0]["id"],
            "save": "",
            "a_resource_json_field": json_value,
            "name": dataset["name"],
        }

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id=dataset["id"])

        assert dataset["resources"][0]["a_resource_json_field"] == value


@pytest.mark.usefixtures("clean_db")
class TestSubfieldDatasetForm(object):
    def test_dataset_form_includes_subfields(self, app, sysadmin_env):
        response = _get_package_new_page(app, sysadmin_env, 'test-subfields')
        form = BeautifulSoup(response.body).select("#dataset-edit")[0]
        assert form.select("fieldset[name=scheming-repeating-subfields]")

    def test_dataset_form_create(self, app, sysadmin_env):
        data = {"save": "", "_ckan_phase": 1}

        data["name"] = "subfield_dataset_1"
        data["citation-0-originator"] = ['mei', 'ahmed']
        data["contact_address-0-address"] = 'anyplace'

        data["contact_point-0-name"] = 'first'
        data["contact_point-0-address-0-country"] = 'no'
        data["contact_point-0-address-1-country"] = 'such'
        data["contact_point-1-name"] = 'second'
        data["contact_point-1-address-0-country"] = 'country'

        url = '/test-subfields/new'

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id="subfield_dataset_1")
        assert dataset["citation"] == [{'originator': ['mei', 'ahmed']}]
        assert dataset["contact_address"] == [{'address': 'anyplace'}]
        assert dataset["contact_point"] == [{'name': 'first', 'address': [{'country': 'no'}, {'country': 'such'}]}, {'name': 'second', 'address': [{'country': 'country'}]}]

    def test_dataset_form_update(self, app, sysadmin_env):
        dataset = Dataset(
            type="test-subfields",
            citation=[{'originator': ['mei']}, {'originator': ['ahmed']}],
            contact_address=[{'address': 'anyplace'}],
            contact_point=[{'name': 'first', 'address': [{'country': 'no'}]}, {'name': 'second', 'address': [{'country': 'such'}, {'country': 'country'}]}])

        response = _get_package_update_page(
            app, dataset["id"], sysadmin_env
        )
        form = BeautifulSoup(response.body).select_one("#dataset-edit")
        assert form.select_one(
            "input[name=citation-1-originator]"
        ).attrs['value'] == 'ahmed'

        data = {"save": ""}
        data["citation-1-originator"] = ['umet']
        data["contact_address-0-address"] = 'home'
        data["contact_point-1-name"] = 'second'
        data["contact_point-1-address-0-country"] = 'country'
        data["name"] = dataset["name"]

        url = '/test-subfields/edit/' + dataset["id"]

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id=dataset["id"])

        assert dataset["citation"] == [{'originator': ['umet']}]
        assert dataset["contact_address"] == [{'address': 'home'}]
        assert dataset["contact_point"] == [{'name': 'second', 'address': [{'country': 'country'}]}]



@pytest.mark.usefixtures("clean_db")
class TestSubfieldResourceForm(object):
    def test_resource_form_includes_subfields(self, app, sysadmin_env):
        dataset = Dataset(type="test-subfields", citation=[{'originator': 'na'}])

        response = _get_resource_new_page(app, dataset["id"], sysadmin_env)
        form = BeautifulSoup(response.body).select_one("#resource-edit")
        assert form.select("fieldset[name=scheming-repeating-subfields]")

    def test_resource_form_create(self, app, sysadmin_env):
        dataset = Dataset(type="test-subfields", citation=[{'originator': 'na'}])

        response = _get_resource_new_page(app, dataset["id"], sysadmin_env)

        url = h.url_for(
            "test-subfields_resource.new", id=dataset["id"]
        )
        if not url.startswith('/'):  # ckan < 2.9
            url = '/dataset/new_resource/' + dataset["id"]

        data = {"id": "", "save": ""}
        data["schedule-0-impact"] = "P"

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id=dataset["id"])

        assert dataset["resources"][0]["schedule"] == [{"impact": "P"}]

    def test_resource_form_update(self, app, sysadmin_env):
        dataset = Dataset(
            type="test-subfields",
            citation=[{'originator': 'na'}],
            resources=[
                {
                    "url": "http://example.com/data.csv",
                    "schedule": [
                        {"impact": "A", "frequency": "1m"},
                        {"impact": "P", "frequency": "7d"},
                    ]
                }
            ],
        )

        response = _get_resource_update_page(
            app, dataset["id"], dataset["resources"][0]["id"], sysadmin_env
        )
        form = BeautifulSoup(response.body).select_one("#resource-edit")
        opt7d = form.find_all('option', {'value': '7d'})
        assert 'selected' not in opt7d[0].attrs
        assert 'selected' in opt7d[1].attrs
        assert 'selected' not in opt7d[2].attrs  # blank subfields

        url = h.url_for(
            "test-schema_resource.edit",
            id=dataset["id"],
            resource_id=dataset["resources"][0]["id"],
        )
        if not url.startswith('/'):  # ckan < 2.9
            url = '/dataset/{ds}/resource_edit/{rs}'.format(
                ds=dataset["id"],
                rs=dataset["resources"][0]["id"]
            )

        data = {"id": dataset["resources"][0]["id"], "save": ""}
        data["schedule-0-frequency"] = '1y'
        data["schedule-0-impact"] = 'A'
        data["schedule-1-frequency"] = '1m'
        data["schedule-1-impact"] = 'P'

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id=dataset["id"])

        assert dataset["resources"][0]["schedule"] == [
            {"frequency": '1y', "impact": 'A'},
            {"frequency": '1m', "impact": 'P'},
        ]

    def test_resource_form_create_with_datetime_tz(self, app, sysadmin_env):
        dataset = Dataset(type="test-schema")

        url = h.url_for("test-schema_resource.new", id=dataset["id"])
        if not url.startswith("/"):  # ckan < 2.9
            url = "/dataset/new_resource/" + dataset["id"]

        date = "2001-12-12"
        time = "12:12"
        tz = "UTC"

        data = {
            "id": "",
            "save": "",
            "datetime_tz_date": date,
            "datetime_tz_time": time,
            "datetime_tz_tz": tz,
        }

        _post_data(app, url, data, sysadmin_env)

        dataset = call_action("package_show", id=dataset["id"])

        assert dataset["resources"][0]["datetime_tz"] == f"{date}T{time}:00"


@pytest.mark.usefixtures("with_plugins", "clean_db")
class TestDatasetFormPages(object):
    def test_dataset_form_pages_new(self, app, sysadmin_env):
        response = _get_package_new_page(app, sysadmin_env, 'test-formpages')
        form = BeautifulSoup(response.body).select_one("#dataset-edit")
        assert form.select("input[name=test_first]")
        assert not form.select("input[name=test_second]")
        assert 'First Page' == form.select_one('ol.stages li.first.active').text.strip()

        response = _post_data(app, '/test-formpages/new', {'name': 'fp'}, sysadmin_env)
        assert response.location.endswith('/test-formpages/new/fp/2')

        response = app.get('/test-formpages/new/fp/2', headers=sysadmin_env)
        form = BeautifulSoup(response.body).select_one("#dataset-edit")
        assert not form.select("input[name=test_first]")
        assert form.select("input[name=test_second]")
        assert 'Second Page' == form.select_one('ol.stages li.active').text.strip()

        response = _post_data(app, '/test-formpages/new/fp/2', {}, sysadmin_env)
        assert response.location.endswith('/test-formpages/fp/resource/new')

        response = app.get('/test-formpages/fp/resource/new', headers=sysadmin_env)
        form = BeautifulSoup(response.body).select_one("#resource-edit")
        assert 'Add data' == form.select_one('ol.stages li.active').text.strip()
        assert 'First Page' == form.select_one('ol.stages li.first').text.strip()

    @pytest.mark.ckan_config(
        "ckan.dataset.create_on_ui_requires_resources", False
    )
    def test_dataset_form_pages_new_without_resources(self, app, sysadmin_env):
        # same values the dataset form sends
        data = {'name': 'fp-no-res', '_ckan_phase': 'dataset_new_1', 'save': ''}
        response = _post_data(app, '/test-formpages/new', data, sysadmin_env)
        assert response.location.endswith('/test-formpages/new/fp-no-res/2')

        data = {'test_second': 'second', '_ckan_phase': '2', 'save': ''}
        response = _post_data(
            app, '/test-formpages/new/fp-no-res/2', data, sysadmin_env
        )
        # no resource form, straight to the dataset page
        assert response.location.endswith('/test-formpages/fp-no-res')

        dataset = call_action('package_show', id='fp-no-res')
        assert dataset['state'] == 'active'
        assert dataset['test_second'] == 'second'
        assert dataset['resources'] == []

    @pytest.mark.ckan_config(
        "ckan.dataset.create_on_ui_requires_resources", True
    )
    def test_dataset_form_pages_new_requires_resources(self, app, sysadmin_env):
        data = {'name': 'fp-res', '_ckan_phase': 'dataset_new_1', 'save': ''}
        response = _post_data(app, '/test-formpages/new', data, sysadmin_env)
        assert response.location.endswith('/test-formpages/new/fp-res/2')

        data = {'test_second': 'second', '_ckan_phase': '2', 'save': ''}
        response = _post_data(
            app, '/test-formpages/new/fp-res/2', data, sysadmin_env
        )
        assert response.location.endswith('/test-formpages/fp-res/resource/new')

        dataset = call_action('package_show', id='fp-res')
        assert dataset['state'] == 'draft'

    @pytest.mark.ckan_config(
        "ckan.dataset.create_on_ui_requires_resources", False
    )
    def test_dataset_form_pages_draft_new_without_resources(
            self, app, sysadmin_env):
        Dataset(type='test-formpages-draft', name='fpd-no-res', state='draft')

        # a required field is missing, the dataset can't be published yet
        data = {'_ckan_phase': '2', 'save': ''}
        response = _post_data(
            app, '/test-formpages-draft/new/fpd-no-res/2', data, sysadmin_env
        )
        form = BeautifulSoup(response.body).select_one("#dataset-edit")
        errors = form.select_one('div.error-explanation').text
        assert 'Version: Missing value' in re.sub(r'\s+', ' ', errors)
        assert form.select("input[name=version]")

        dataset = call_action('package_show', id='fpd-no-res')
        assert dataset['state'] == 'draft'

        data = {'version': '1', '_ckan_phase': '2', 'save': ''}
        response = _post_data(
            app, '/test-formpages-draft/new/fpd-no-res/2', data, sysadmin_env
        )
        assert response.location.endswith('/test-formpages-draft/fpd-no-res')

        dataset = call_action('package_show', id='fpd-no-res')
        assert dataset['state'] == 'active'
        assert dataset['version'] == '1'

    def test_dataset_form_pages_draft_new(self, app, sysadmin_env):
        response = _get_package_new_page(app, sysadmin_env, 'test-formpages-draft')
        form = BeautifulSoup(response.body).select_one("#dataset-edit")
        assert 'Missing required field: Description' == form.select_one('ol.stages li.first a[data-bs-toggle=tooltip]')['title']
        assert 'Missing required field: Version' == form.select_one('ol.stages li:nth-of-type(2) a[data-bs-toggle=tooltip]')['title']

        _post_data(app, '/test-formpages-draft/new', {'name': 'fpd'}, sysadmin_env)

        response = app.get('/test-formpages-draft/new/fpd/2', headers=sysadmin_env)
        form = BeautifulSoup(response.body).select_one("#dataset-edit")
        assert 'Missing required field: Description' == form.select_one('ol.stages li.first a[data-bs-toggle=tooltip]')['title']
        assert 'Missing required field: Version' == form.select_one('ol.stages li:nth-of-type(2) a[data-bs-toggle=tooltip]')['title']

        _post_data(app, '/test-formpages-draft/new/fpd/2', {}, sysadmin_env)

        response = app.get('/test-formpages-draft/fpd/resource/new', headers=sysadmin_env)
        form = BeautifulSoup(response.body).select_one("#resource-edit")
        assert 'Missing required field: Description' == form.select_one('ol.stages li.first a[data-bs-toggle=tooltip]')['title']
        assert 'Missing required field: Version' == form.select_one('ol.stages li:nth-of-type(2) a[data-bs-toggle=tooltip]')['title']

        if check_ckan_version(min_version="2.12.0a0"):
            # requires https://github.com/ckan/ckan/pull/8309
            # or ckan raises an uncaught ValidationError
            response = _post_data(app, '/test-formpages-draft/fpd/resource/new', {'url':'http://example.com', 'save':'go-metadata', 'id': ''}, sysadmin_env)
            form = BeautifulSoup(response.body).select_one("#resource-edit")
            assert 'Name:' in form.select_one('div.error-explanation').text

            response = _post_data(app, '/test-formpages-draft/fpd/resource/new', {'url':'http://example.com', 'name': 'example', 'save':'go-metadata', 'id': ''}, sysadmin_env)
            form = BeautifulSoup(response.body).select_one("#resource-edit")
            errors = form.select_one('div.error-explanation').text
            errors = re.sub(r'\s+', ' ', errors)
            assert 'Description: Missing value' in errors
            assert 'Version: Missing value' in errors
            assert 'Resource 1: Name: Missing value' in errors
