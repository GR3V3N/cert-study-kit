"""Working with External Data: worked example. The questions themselves are in EXAMPLE-Question-Bank.txt, linked by number."""


def d_coalesce(g):
    g.list("st", 0, 0, 11.4, 5.5, "Import set table: Supplier laptops", "", [("u_serial", .5), ("u_room", .5)],
           [(["LT-100", "Room 4"], 1, None), (["LT-200", "Room 9"], 1, None)])
    g.form("tm", 12.5, 0, 11.5, 5.5, "Transform Map", "Supplier laptops",
           [("Source table", "Supplier laptops", 2, "ro"), ("Target table", "Laptops", 2, "ro"), ("Field map 1", "u_serial  to  Serial number", 2, "hl"), ("Field map 2", "u_room  to  Room", 2, "")], at=2)
    g.list("no", 0, 6.5, 11.4, 5.5, "Laptops: no coalesce field", "", [("Serial number", .5), ("Room", .5)],
           [(["LT-100", "Room 2"], 3, None), (["LT-100", "Room 4"], 3, "bad"), (["LT-200", "Room 9"], 3, None)], at=3)
    g.list("yes", 12.5, 6.5, 11.5, 5.5, "Laptops: coalesce on Serial number", "", [("Serial number", .36), ("Room", .28), ("Result", .36)],
           [(["LT-100", "Room 4", "Updated"], 4, "good"), (["LT-200", "Room 9", "Inserted"], 4, "good")], at=4)


C3 = dict(
    title="Coalesce decides: update or insert", draw=d_coalesce,
    beats=[
        ("Imported data does not go straight into your real table. The file is first loaded into an import set table. Think of it as a loading dock, where rows wait before they are moved inside.",
         1, "The file lands in a staging table first, not in your real table."),
        ("A transform map then moves the rows. Each field map pairs one staging column with one target field. Here, the serial column goes to serial number, and the room column goes to room.",
         2, "The transform map pairs staging columns with target fields."),
        ("Now the second load arrives. Laptop one hundred is already in the target table, but it has moved to room four. With no coalesce field, nothing is compared, so you get a second laptop one hundred.",
         3, "No coalesce field: every load adds the same rows again."),
        ("With coalesce on the serial number, each row looks for its match first. Laptop one hundred is found, so its room is updated. Laptop two hundred is not found, so it is inserted.",
         4, "Match found: update. No match: insert.")],
    q=dict(n=3,
           why="Coalesce tells the transform which field identifies a record. If the serial number is already in the target table, that record is updated. If it is not, a new one is inserted.",
           why_cap="Coalesce on serial number: a match updates the record, no match inserts one.",
           trap=(1, "Tidying the import set table only removes staging rows. The next load still does not compare anything with the target table, so the duplicates keep coming.",
                 "Staging cleanup does not compare rows with the target table, so duplicates continue.")),
    refs=[
        ("Updating records using coalesce", "Updating records using coalesce; No coalesce; Multiple-field coalesce",
         "https://www.servicenow.com/docs/r/zurich/integrate-applications/system-import-sets/c_ImportSetCoalesce.html"),
        ("Create a field map", "Procedure: the Coalesce field",
         "https://www.servicenow.com/docs/r/zurich/integrate-applications/system-import-sets/t_CreatingAFieldMap.html"),
        ("Import sets key concepts", "Import sets terminology",
         "https://www.servicenow.com/docs/r/zurich/integrate-applications/system-import-sets/c_ImportSetsKeyConcepts.html")],
    note="If several fields are set to coalesce, all of them must match before a record is updated; otherwise a new record is inserted. Coalesce only on fields with unique values: if several target records match, only the first is updated.")


def d_rest(g):
    g.script("bad", 0, 0, 11.2, 5.4, "Business Rule: Get exchange rate", ['// address and login in the script', ('var url = "https://api.example.com/...";', 1, "bad"), ('var user = "loan_app";', 1, "bad"), ('var pass = "********";', 1, "bad")])
    g.form("rec", 12.2, 0, 11.8, 6.2, "REST Message", "Exchange Rates",
           [("Endpoint", "https://api.example.com/${currency}", 2, ""), ("Authentication type", "Basic", 2, "good"), ("Basic auth profile", "Rates login", 2, "ref good"), ("HTTP Methods", "get", 2, "")], at=2)
    g.form("tst", 0, 6.5, 11.2, 5.5, "HTTP Method", "get",
           [("Test value: currency", "EUR", 3, ""), ("HTTP status", "200", 3, "good"), ("Response", '{"rate": 7.46}', 3, "good")], at=3, buttons=("Test",))
    g.script("js", 12.2, 7.3, 11.8, 4.7, "Business Rule: the script that is left", [("var r = new sn_ws.RESTMessageV2(", 4, "hl"), ("    'Exchange Rates', 'get');", 4, "hl"), "r.setStringParameter('currency', code);", "var response = r.execute();"], at=4)


C4 = dict(
    title="Put the connection in a REST Message", draw=d_rest,
    beats=[
        ("Picture the web address, the user name and the password typed into a business rule. It works, until the password changes. Then you must search every script for it. And anyone who can read the script can read the password.",
         1, "Address and password in a script: exposed, and hard to change."),
        ("A REST Message record holds those details instead. It has the endpoint, the authentication with its saved profile, and HTTP methods such as get or post. The part that varies, here the currency, is a variable.",
         2, "The record holds endpoint, authentication and HTTP methods."),
        ("You can test it before writing any code. Give the variable a test value, such as euro, and select Test on the HTTP method. You see the status and the response body, so check both.",
         3, "Test the method in the record: check the status and the body."),
        ("The script is now short. It names the message and the method, sets the currency, and runs. There is no address and no password in it. The Preview script usage link can even generate a starting script.",
         4, "The script only names the message and method, then executes.")],
    q=dict(n=4,
           why="A REST Message record keeps the endpoint, authentication and methods in one place, and you can test each method there. The script then calls it by name, with REST Message V two.",
           why_cap="The record holds endpoint and authentication, and can be tested. The script calls it by name.",
           trap=(0, "A script include avoids repeating the code, but the password is still written in a script. And you still have no record where you can test the call.",
                 "A script include is still a script: the password is only moved, not taken out."),
           opts_say="A. Move the address and password to a script include that all other scripts call. B. Create a REST Message record and call it with REST Message V two. C. Create a Scripted REST A P I in the app and let the rates service sign in to it. D. Import the rates with a transform script that contains the address and login."),
    refs=[
        ("Create a REST message", "Procedure",
         "https://www.servicenow.com/docs/r/zurich/api-reference/web-services/t_ConfiguringARESTMessage.html"),
        ("Testing REST message HTTP methods", "Procedure",
         "https://www.servicenow.com/docs/r/zurich/api-reference/web-services/c_TestingMethods.html"),
        ("RESTMessageV2 - Scoped, Global", "RESTMessageV2(String name, String methodName)",
         "https://www.servicenow.com/docs/r/zurich/api-reference/server-api-reference/c_RESTMessageV2API.html")],
    note="In a flow, the REST step is an alternative. It requires an Integration Hub subscription.")


CONCEPTS = [C3, C4]
