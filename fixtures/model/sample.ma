//Maya ASCII 2026 scene
//Name: Fixture.ma
//Codeset: 1252
requires maya "2026";
currentUnit -l centimeter -a degree -t film;
fileInfo "application" "file-format";
createNode transform -n "Fixture";
createNode mesh -n "FixtureShape" -p "Fixture";
	setAttr -s 3 ".vt[0:2]"  0 0 0 1 0 0 0 1 0;
	setAttr -s 3 ".ed[0:2]"  0 1 0 1 2 0 2 0 0;
	setAttr -s 1 ".fc[0]" -type "polyFaces"
		f 3 0 1 2;
// End of Fixture.ma
