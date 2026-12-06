import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:molecule_app/main.dart';

void main() {
  testWidgets('example molecule fills the structure field', (tester) async {
    await tester.pumpWidget(const MoleculeApp());
    expect(find.text('Explore solubility.'), findsOneWidget);
    await tester.tap(find.text('Water · O'));
    await tester.pump();
    final field = tester.widget<TextField>(find.byType(TextField).first);
    expect(field.controller!.text, 'O');
  });

  testWidgets('empty structure produces a useful message', (tester) async {
    await tester.pumpWidget(const MoleculeApp());
    await tester.enterText(find.byType(TextField).first, '');
    await tester.tap(find.text('Predict solubility'));
    await tester.pump();
    expect(find.text('Enter a SMILES string and a valid server port.'), findsOneWidget);
  });
}
